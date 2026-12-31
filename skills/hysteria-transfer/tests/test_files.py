"""Single-file protocol regression tests. No SSH, VPN, or external machines."""
import hashlib
import os
from pathlib import Path
import socket
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import transfer_peer as files


class Interrupt:
    """Cut a real payload write after a non-block-aligned prefix."""

    def __init__(self, conn):
        self.conn = conn

    def __getattr__(self, name):
        return getattr(self.conn, name)

    def sendall(self, chunk):
        if len(chunk) > 9001:
            self.conn.sendall(chunk[:9001])
            raise ConnectionResetError("simulated disconnect")
        self.conn.sendall(chunk)


class Copies(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.folder = Path(temp.name)
        self.source = self.folder / "原件 with spaces.bin"
        self.dest = self.folder / "副本 – café.bin"
        self.data = bytes(range(256)) * 1200 + b"end"
        self.source.write_bytes(self.data)

    def pair(self, direction="send", *, interrupt=False, state=None, fails=False):
        """Run the real protocol with the local state on the requested end."""
        def run(sock, sending):
            with sock:
                sock.settimeout(5)
                local = sending == (direction == "send")
                try:
                    if sending:
                        conn = Interrupt(sock) if interrupt else sock
                        return files.send_file(conn, self.source, state if local else None)
                    return files.receive_file(sock, self.dest, state if local else None)
                except (ValueError, OSError) as exc:
                    if not fails or isinstance(exc, socket.timeout):
                        raise
                    return exc

        tx, rx = socket.socketpair()
        with ThreadPoolExecutor(max_workers=2) as pool:
            sender = pool.submit(run, tx, True)
            receiver = pool.submit(run, rx, False)
            a, b = sender.result(), receiver.result()
        if fails:
            self.assertIsInstance(a, Exception)
            self.assertIsInstance(b, Exception)
            return a, b
        self.assertEqual(a, b)
        self.assertEqual(a[:2], (len(self.data), hashlib.sha256(self.data).hexdigest()))
        self.assertEqual(self.source.read_bytes(), self.data)
        self.assertEqual(self.dest.read_bytes(), self.data)
        self.assertFalse(list(self.folder.glob("*.part")))
        return a[2]

    def partial(self):
        part, = self.folder.glob("*.part")
        return part

    def test_fresh_and_already_complete(self):
        for direction in ("send", "receive"):
            with self.subTest(direction=direction):
                phases = []
                state = {"phase": phases.append}
                self.assertEqual(self.pair(direction, state=state), 0)
                self.assertEqual(phases, ["verification", "data", "verification"])
                before = self.dest.stat()
                phases.clear()
                self.assertEqual(self.pair(direction, state=state), len(self.data))
                self.assertEqual(phases, ["verification"])
                self.assertTrue(os.path.samestat(before, self.dest.stat()))
                self.assertEqual(before.st_mtime_ns, self.dest.stat().st_mtime_ns)
                self.dest.unlink()

    def test_empty_file(self):
        self.data = b""
        self.source.write_bytes(self.data)
        for direction in ("send", "receive"):
            phases = []
            self.assertEqual(self.pair(direction, state={"phase": phases.append}), 0)
            self.assertEqual(phases, ["verification"])
            self.dest.unlink()

    def test_conflicting_destination_is_preserved(self):
        for conflict in (b"short", self.data[::-1]):
            self.dest.write_bytes(conflict)
            _, error = self.pair(fails=True)
            self.assertIn("Destination exists", str(error))
            self.assertEqual(self.dest.read_bytes(), conflict)
            self.assertFalse(list(self.folder.glob("*.part")))

    def test_interruption_and_exact_resume(self):
        for direction in ("send", "receive"):
            with self.subTest(direction=direction):
                state = {}
                self.pair(direction, interrupt=True, state=state, fails=True)
                self.assertFalse(self.dest.exists())
                self.assertEqual(self.partial().read_bytes(), self.data[:9001])
                self.assertEqual(self.pair(direction, state=state), 9001)
                self.dest.unlink()

    def test_conflicting_prefix_is_never_appended_to(self):
        self.pair(interrupt=True, fails=True)
        part = self.partial()
        part.write_bytes(b"wrong")
        error, _ = self.pair(fails=True)
        self.assertIn("Partial file differs", str(error))
        self.assertEqual(part.read_bytes(), b"wrong")
        self.assertFalse(self.dest.exists())

    def test_bad_final_digest_never_publishes(self):
        digest = files.digest

        def corrupt(stream, count):
            if isinstance(stream.name, int) and count == len(self.data):
                return bytes(32)
            return digest(stream, count)

        with patch.object(files, "digest", corrupt):
            _, error = self.pair(fails=True)
        self.assertIn("SHA-256 or size mismatch", str(error))
        self.assertFalse(self.dest.exists())
        self.assertEqual(self.partial().read_bytes(), self.data)

    def test_concurrent_writer_keeps_its_lock(self):
        self.pair(interrupt=True, fails=True)
        part = self.partial()
        with part.open("r+b") as owner:
            files.lock_partial(owner)
            _, error = self.pair(fails=True)
            self.assertIsInstance(error, OSError)
        self.assertEqual(part.read_bytes(), self.data[:9001])
        self.assertFalse(self.dest.exists())

    def test_destination_appears_at_publication(self):
        method = "rename" if os.name == "nt" else "link"
        publish = getattr(os, method)

        def race(part, dest):
            dest.write_bytes(b"other transfer")
            return publish(part, dest)

        with patch.object(os, method, race):
            _, error = self.pair(fails=True)
        self.assertIsInstance(error, FileExistsError)
        self.assertEqual(self.dest.read_bytes(), b"other transfer")
        self.assertEqual(self.partial().read_bytes(), self.data)

    def test_verified_destination_is_replaced_before_ack(self):
        self.dest.write_bytes(self.data)
        original = files.unchanged
        old = self.folder / "renamed.bin"
        calls = 0

        def replace(path, initial):
            nonlocal calls
            if path == self.dest:
                calls += 1
                if calls == 2:
                    self.dest.rename(old)
                    self.dest.write_bytes(b"new owner")
            return original(path, initial)

        with patch.object(files, "unchanged", replace):
            _, error = self.pair(fails=True)
        self.assertIn("File changed", str(error))
        self.assertEqual(old.read_bytes(), self.data)
        self.assertEqual(self.dest.read_bytes(), b"new owner")

    def test_source_changes_while_hashing(self):
        digest = files.digest

        def append(stream, count):
            result = digest(stream, count)
            if getattr(stream, "name", None) == str(self.source):
                with self.source.open("ab") as out:
                    out.write(b"new data")
            return result

        with patch.object(files, "digest", append):
            error, _ = self.pair(fails=True)
        self.assertIn("File changed", str(error))
        self.assertFalse(self.dest.exists())

    def test_source_changes_between_attempts(self):
        for direction in ("send", "receive"):
            state = {}
            self.source.write_bytes(self.data)
            self.pair(direction, interrupt=True, state=state, fails=True)
            self.source.write_bytes(self.data[::-1])
            a, b = self.pair(direction, state=state, fails=True)
            self.assertIn("Source changed between attempts", str((a, b)))
            self.assertFalse(self.dest.exists())
            self.assertEqual(self.partial().read_bytes(), self.data[:9001])
            self.partial().unlink()


if __name__ == "__main__":
    unittest.main()
