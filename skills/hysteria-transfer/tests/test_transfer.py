"""Offline SSH lifecycle, retry and receipt tests."""
import contextlib
import io
import json
from pathlib import Path
import subprocess
import sys
import unittest
from unittest.mock import MagicMock, patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import transfer as t

ARGS = ["transfer.py", "send", "--peer", "peer", "--relay", "relay",
        "--socks-port", "1080", "--platform", "linux", "/src", "/dst"]
VERIFIED = (12001, "a" * 64, 9001)


class Attempts(unittest.TestCase):
    def setUp(self):
        self.out = io.StringIO()
        self.err = io.StringIO()
        self.clock = 0.0
        self.stack = contextlib.ExitStack()
        self.addCleanup(self.stack.close)
        for ctx in (contextlib.redirect_stdout(self.out), contextlib.redirect_stderr(self.err),
                    patch.object(sys, "argv", ARGS), patch.object(t.time, "sleep", self.advance),
                    patch.object(t.time, "monotonic", lambda: self.clock)):
            self.stack.enter_context(ctx)

    def advance(self, seconds):
        self.clock += seconds

    def test_retry_boundary(self):
        for failure, count in [
            (ConnectionError("lost connection"), 3),
            (subprocess.TimeoutExpired(["ssh", "relay"], 25), 3),
            (subprocess.TimeoutExpired("/usr/bin/ssh relay", 25), 3),
            (subprocess.TimeoutExpired(["openssl", "req"], 20), 1),
            (ValueError("Peer refused transfer"), 1),
            (ValueError("SHA-256 mismatch"), 1),
            (ValueError("Unsafe path"), 1),
            (PermissionError("refused"), 1),
        ]:
            with self.subTest(failure=failure), patch.object(t, "transfer", side_effect=failure) as run:
                with self.assertRaises(type(failure)):
                    t.main()
                self.assertEqual(run.call_count, count)
                self.assertEqual(self.out.getvalue(), "")

    def test_result_distinguishes_resumed_payload_and_phases(self):
        def transfer(args, state):
            self.assertIn("setup", self.err.getvalue().lower())
            if run.call_count == 1:
                self.advance(1)
                raise ConnectionError("offline")
            self.advance(2)
            state["phase"]("verification")
            self.advance(1)
            state["phase"]("data")
            self.advance(4)
            state["phase"]("verification")
            self.advance(3)
            state["phase"]("cleanup")
            self.advance(.5)
            return VERIFIED

        with patch.object(t, "transfer", side_effect=transfer) as run:
            t.main()
        receipt = json.loads(self.out.getvalue())
        self.assertEqual(receipt["attempts"], 2)
        self.assertEqual(receipt["bytes"], 12001)
        self.assertEqual(receipt["resumed_from"], 9001)
        self.assertEqual(receipt["bytes_transferred"], 3000)
        self.assertEqual(receipt["phase_seconds"], {
            "setup": 2, "data": 4, "verification": 4, "cleanup": .5, "retries": 4})
        self.assertEqual(receipt["seconds"], 14.5)
        self.assertEqual(receipt["relay_cleanup"], "verified")

    def test_verifying_existing_file_sends_no_payload(self):
        with patch.object(t, "transfer", return_value=(12001, "b" * 64, 12001)):
            t.main()
        receipt = json.loads(self.out.getvalue())
        self.assertEqual(receipt["bytes_transferred"], 0)
        self.assertEqual(receipt["phase_seconds"]["data"], 0)

    def simulate_peer(self):
        self.stack.enter_context(patch.object(t, "file_path", return_value=Path("/src")))
        self.stack.enter_context(patch.object(t, "regular"))
        self.stack.enter_context(patch.object(t, "server_identity", return_value=(None, "test")))
        self.stack.enter_context(patch.object(t, "tunnel", return_value=contextlib.nullcontext(49153)))
        listener = self.stack.enter_context(patch.object(t.socket, "create_server"))
        server = listener.return_value.__enter__.return_value
        server.accept.side_effect = t.socket.timeout()
        peer = self.stack.enter_context(patch.object(t.subprocess, "Popen"))
        peer.return_value.stdin = io.BytesIO()
        peer.return_value.poll.return_value = peer.return_value.wait.return_value = 3
        return peer

    def test_peer_refusal_at_connection_is_terminal(self):
        peer = self.simulate_peer()
        with self.assertRaisesRegex(ValueError, "Peer refused"):
            t.main()
        peer.assert_called_once()
        self.assertFalse(self.out.getvalue())

    def test_peer_stop_timeout_after_verification_preserves_receipt(self):
        def copy(args, state):
            t.cleanup(MagicMock(), state)
            return VERIFIED

        with patch.object(t, "transfer", side_effect=copy) as run, \
                patch.object(t, "stop", side_effect=subprocess.TimeoutExpired(["ssh"], 5)):
            with self.assertRaises(SystemExit) as result:
                t.main()
        self.assertEqual(result.exception.code, 2)
        run.assert_called_once()
        receipt = json.loads(self.out.getvalue())
        self.assertEqual(receipt["sha256"], VERIFIED[1])
        self.assertEqual(receipt["relay_cleanup"], "unconfirmed")

    def simulate_forward(self, *, binding="127.0.0.1", error=None):
        """Exercise the actual tunnel and retry loop with disposable fake processes."""
        self.events = []

        def launch(command, *, stdin, stdout, stderr):
            self.assertIn("ExitOnForwardFailure=yes", command)
            forward = command[command.index("-R") + 1]
            self.assertEqual(forward, "127.0.0.1:49153:127.0.0.1:12345")
            self.assertIn("sport = :49153", command[-1])
            self.events.append("open")
            proc = MagicMock()
            proc.poll.return_value = None
            proc.wait.side_effect = lambda timeout: self.events.append("stopped")
            if error:
                stderr.write(error)
                proc.returncode = proc.poll.return_value = 255
            elif binding:
                stdout.write(f"LISTEN 0 128 {binding}:49153 0.0.0.0:*\nREADY\n".encode())
                stdout.flush()
            return proc

        def check(command, **kwargs):
            self.assertIn("ClearAllForwardings=yes", command)
            self.assertIn("sport = :49153", command[-1])
            self.events.append("checked")
            return ""

        def copy(args, state):
            with t.tunnel(args.relay, 12345, state):
                self.events.append("copied")
                return VERIFIED

        self.stack.enter_context(patch.object(t.secrets, "randbelow", return_value=1))
        self.stack.enter_context(patch.object(t.subprocess, "Popen", side_effect=launch))
        self.check = self.stack.enter_context(patch.object(t.subprocess, "check_output", side_effect=check))
        self.stack.enter_context(patch.object(t, "transfer", side_effect=copy))

    def test_missing_forward_report_checks_exact_port_before_each_retry(self):
        self.simulate_forward(binding=None)
        with self.assertRaisesRegex(TimeoutError, "did not report"):
            t.main()
        self.assertEqual(self.events, ["open", "stopped", "checked"] * 3)
        self.assertEqual(self.out.getvalue(), "")

    def test_ssh_connect_timeout_retries_after_exit(self):
        self.simulate_forward(error=b"ssh: connect to host relay: Connection timed out")
        with self.assertRaises(TimeoutError):
            t.main()
        self.assertEqual(self.events, ["open", "checked"] * 3)

    def test_host_key_refusal_is_terminal(self):
        self.simulate_forward(error=b"Host key verification failed.")
        with self.assertRaisesRegex(ValueError, "Host key"):
            t.main()
        self.assertEqual(self.events, ["open", "checked"])

    def test_public_listener_is_rejected(self):
        self.simulate_forward(binding="0.0.0.0")
        with self.assertRaisesRegex(ValueError, "loopback only"):
            t.main()
        self.assertEqual(self.events, ["open", "stopped", "checked"])

    def test_listener_still_present_stops_retries(self):
        self.simulate_forward(binding=None)
        self.check.side_effect = None
        self.check.return_value = "LISTEN 0 64 127.0.0.1:49153 0.0.0.0:*\n"
        with self.assertRaises(TimeoutError):
            t.main()
        self.assertEqual(self.events, ["open", "stopped"])
        self.check.assert_called_once()
        self.assertIn("49153", self.err.getvalue())
        self.assertIn("Listener still present", self.err.getvalue())

    def test_owned_process_stop_failure_is_terminal(self):
        self.simulate_forward(binding=None)
        with patch.object(t, "stop", side_effect=subprocess.TimeoutExpired(["ssh"], 5)):
            with self.assertRaisesRegex(TimeoutError, "did not report"):
                t.main()
        self.assertEqual(self.events, ["open"])
        self.assertIn("Confirm cleanup", self.err.getvalue())

    def test_only_cleanup_is_retried_after_verification(self):
        self.simulate_forward()
        self.check.side_effect = [subprocess.TimeoutExpired(["ssh"], 25), ""]
        t.main()
        self.assertEqual(self.events, ["open", "copied", "stopped"])
        self.assertEqual(self.check.call_count, 2)
        receipt = json.loads(self.out.getvalue())
        self.assertEqual(receipt["attempts"], 1)
        self.assertEqual(receipt["phase_seconds"]["cleanup"], 2)
        self.assertEqual(receipt["relay_cleanup"], "verified")

    def test_unreachable_relay_retains_receipt(self):
        self.simulate_forward()
        self.check.side_effect = subprocess.CalledProcessError(255, ["ssh"])
        with self.assertRaises(SystemExit) as result:
            t.main()
        self.assertEqual(result.exception.code, 2)
        self.assertEqual(self.events, ["open", "copied", "stopped"])
        self.assertEqual(self.check.call_count, 2)
        receipt = json.loads(self.out.getvalue())
        self.assertEqual(receipt["relay_cleanup"], "unconfirmed")
        self.assertEqual(receipt["sha256"], VERIFIED[1])


if __name__ == "__main__":
    unittest.main()
