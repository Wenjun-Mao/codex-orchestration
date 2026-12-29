#!/usr/bin/env python3
"""Copy one file via an existing SSH relay and a peer's Hysteria SOCKS5 listener."""

import argparse
import contextlib
import hashlib
import json
import os
from pathlib import Path
import re
import secrets
import shutil
import socket
import ssl
import stat
import subprocess
import sys
import tempfile
import time

LOOPBACK = "127.0.0.1"
BLOCK = 256 * 1024
SSH = ["ssh", "-T", "-o", "BatchMode=yes", "-o", "StrictHostKeyChecking=yes",
       "-o", "ControlMaster=no", "-o", "ControlPath=none", "-o", "ConnectTimeout=15",
       "-o", "ServerAliveInterval=15", "-o", "ServerAliveCountMax=3"]


def require(condition, message):
    if not condition:
        raise ValueError(message)


def read_exact(conn, count, *, verifying=False):
    # Large files on slow disks can take minutes to hash, including a resumed prefix.
    timeout = conn.gettimeout()
    if verifying:
        conn.settimeout(3600)
    data = bytearray()
    try:
        while len(data) < count:
            chunk = conn.recv(count - len(data))
            if not chunk:
                raise ConnectionError("Transfer connection closed")
            data.extend(chunk)
        return bytes(data)
    finally:
        if verifying:
            conn.settimeout(timeout)


def digest(stream, count):
    stream.seek(0)
    h = hashlib.sha256()
    while count:
        block = stream.read(min(BLOCK, count))
        require(block, "File shortened during verification")
        h.update(block)
        count -= len(block)
    return h.digest()


def regular(path):
    item = path.lstat()
    require(stat.S_ISREG(item.st_mode), "Expected a regular file, not a link or directory")
    return item


def unchanged(path, initial):
    current = regular(path)
    require(os.path.samestat(initial, current) and current.st_size == initial.st_size
            and current.st_mtime_ns == initial.st_mtime_ns, f"File changed during transfer: {path}")


def pin(checksum, attempt):
    if attempt is not None:
        require(attempt.setdefault("checksum", checksum) == checksum, "Source changed between attempts")


def send_file(conn, path, attempt=None):
    initial = regular(path)
    size = initial.st_size
    with path.open("rb") as source:
        require(os.path.samestat(initial, os.fstat(source.fileno())), "Source changed")
        checksum = digest(source, size)
        unchanged(path, initial)
        pin(checksum, attempt)
        conn.sendall(size.to_bytes(8, "big") + checksum)
        offset = int.from_bytes(read_exact(conn, 8, verifying=True), "big")
        require(offset <= size, "Invalid resume position")
        prefix = checksum if offset == size else digest(source, offset)
        require(read_exact(conn, 32) == prefix, "Partial file differs. Preserved without appending.")
        conn.sendall(b"+")
        source.seek(offset)
        left = size - offset
        while left:
            block = source.read(min(left, BLOCK))
            require(block, "Source shortened")
            conn.sendall(block)
            left -= len(block)
        unchanged(path, initial)
        conn.sendall(b"OK")
        require(read_exact(conn, 32, verifying=True) == checksum, "Missing destination verification")
    return size, checksum.hex(), offset


def lock_partial(stream):
    if os.name == "nt":
        import msvcrt
        msvcrt.locking(stream.fileno(), msvcrt.LK_NBLCK, 1)
    else:
        import fcntl
        fcntl.flock(stream, fcntl.LOCK_EX | fcntl.LOCK_NB)


def save(conn, dest, size, checksum):
    # Only the selected destination and exact source content share a partial.
    key = hashlib.sha256(os.fsencode(dest.name) + checksum).hexdigest()
    part = dest.with_name(".hysteria-" + key + ".part")
    if os.path.lexists(part):
        regular(part)
    fd = os.open(part, os.O_RDWR | os.O_CREAT | getattr(os, "O_NOFOLLOW", 0), 0o600)
    with os.fdopen(fd, "r+b") as stream:
        lock_partial(stream)
        original = os.fstat(fd)
        require(original.st_nlink == 1 and os.path.samestat(original, regular(part)),
                "Unsafe partial file")
        offset = original.st_size
        require(offset <= size, "Oversized partial file")
        require(shutil.disk_usage(dest.parent).free >= size - offset, "Insufficient disk space")
        conn.sendall(offset.to_bytes(8, "big") + digest(stream, offset))
        # Wait for the sender to check the prefix before accepting any more bytes.
        require(read_exact(conn, 1, verifying=True) == b"+", "Prefix was not verified")
        done = offset
        start = last = time.monotonic()
        while done < size:
            chunk = conn.recv(min(BLOCK, size - done))
            if not chunk:
                raise ConnectionError("Transfer interrupted. Partial retained.")
            stream.write(chunk)
            done += len(chunk)
            now = time.monotonic()
            if now - last >= 30:
                speed = (done - offset) / (now - start)
                print(f"{done}/{size} bytes, {speed / 1e6:.2f} MB/s, "
                      f"~{(size - done) / speed:.0f}s left", file=sys.stderr, flush=True)
                last = now
        require(read_exact(conn, 2) == b"OK", "Source did not confirm completion")
        stream.flush()
        os.fsync(fd)
        verified = os.fstat(fd)
        require(verified.st_size == size and digest(stream, size) == checksum,
                "SHA-256 or size mismatch. Partial retained.")
        unchanged(part, verified)
        if os.name == "nt":
            # Windows rename refuses replacement and needs the writing handle closed.
            stream.close()
            unchanged(part, verified)
            os.rename(part, dest)
        else:
            os.link(part, dest)  # Cannot overwrite a racing destination.
            unchanged(dest, verified)
            unchanged(part, verified)
            part.unlink()
    return offset, verified


def receive_file(conn, path, attempt=None):
    size = int.from_bytes(read_exact(conn, 8, verifying=True), "big")
    checksum = read_exact(conn, 32)
    pin(checksum, attempt)
    if os.path.lexists(path):
        verified = regular(path)
        require(verified.st_size == size, "Destination exists with a different size")
        with path.open("rb") as existing:
            require(os.path.samestat(verified, os.fstat(existing.fileno())), "Destination changed")
            require(digest(existing, size) == checksum, "Destination exists with different contents")
            unchanged(path, verified)
        offset = size
        conn.sendall(size.to_bytes(8, "big") + checksum)
        require(read_exact(conn, 3) == b"+OK", "Source did not confirm completion")
    else:
        offset, verified = save(conn, path, size, checksum)
    unchanged(path, verified)
    conn.sendall(checksum)
    return size, checksum.hex(), offset


def file_path(value):
    path = Path(value).expanduser()
    require(path.is_absolute() and path.name not in ("", ".."), "Specify an absolute file path")
    if os.name == "nt":
        require(len(path.drive) == 2 and ":" not in str(path)[2:] and not path.is_reserved(),
                "Use a regular local drive path")
    require(path.parent.is_dir(), "Parent directory does not exist")
    return path


def server_identity():
    # The remote endpoint receives only the fresh public certificate over SSH.
    ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    with tempfile.TemporaryDirectory() as folder:
        key, cert = Path(folder) / "key.pem", Path(folder) / "cert.pem"
        subprocess.run(["openssl", "req", "-x509", "-newkey", "rsa:2048", "-nodes",
                        "-days", "1", "-subj", "/CN=localhost",
                        "-addext", "subjectAltName=IP:127.0.0.1",
                        "-addext", "basicConstraints=critical,CA:FALSE",
                        "-keyout", str(key), "-out", str(cert)],
                       check=True, capture_output=True, timeout=20)
        ctx.load_cert_chain(cert, key)
        return ctx, cert.read_text()


def via_socks(sock, port):
    # SOCKS5 CONNECT to the SSH forward on the relay's loopback, never a direct fallback.
    sock.sendall(b"\x05\x01\x00")
    require(read_exact(sock, 2) == b"\x05\x00", "SOCKS5 handshake failed")
    sock.sendall(b"\x05\x01\x00\x01" + socket.inet_aton(LOOPBACK) + port.to_bytes(2, "big"))
    reply = read_exact(sock, 4)
    require(reply[:3] == b"\x05\x00\x00", "SOCKS5 connection to relay failed")
    count = read_exact(sock, 1)[0] if reply[3] == 3 else {1: 4, 4: 16}[reply[3]]
    read_exact(sock, count + 2)


def peer(direction, path, socks_port, forward, certificate, token):
    try:
        path = file_path(path)
        ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
        ctx.load_verify_locations(cadata=certificate)
        with socket.create_connection((LOOPBACK, socks_port), timeout=20) as raw:
            via_socks(raw, forward)
            with ctx.wrap_socket(raw, server_hostname=LOOPBACK) as conn:
                conn.settimeout(600)
                conn.sendall(token)
                action = receive_file if direction == "send" else send_file
                action(conn, path)
    except (ValueError, OSError) as exc:
        print(f"Peer: {exc}", file=sys.stderr)
        sys.exit(1 if isinstance(exc, (ConnectionError, socket.timeout, ssl.SSLEOFError)) else 3)


def stop(proc):
    if proc.poll() is None:
        proc.terminate()
        try:
            proc.wait(timeout=5)
        except subprocess.TimeoutExpired:
            proc.kill()
            proc.wait(timeout=5)


def bindings(relay, port):
    # A short SSH outage during cleanup must not restart a verified file copy.
    command = SSH + ["-n", "-o", "ClearAllForwardings=yes", relay,
                     f"ss -H -ltn 'sport = :{port}'"]
    try:
        result = subprocess.check_output(command, timeout=25, text=True)
    except (subprocess.CalledProcessError, subprocess.TimeoutExpired) as exc:
        if isinstance(exc, subprocess.CalledProcessError) and exc.returncode != 255:
            raise
        time.sleep(2)
        result = subprocess.check_output(command, timeout=25, text=True)
    return [line.split()[3] for line in result.splitlines()]


@contextlib.contextmanager
def tunnel(relay, local_port, attempt):
    with tempfile.TemporaryFile() as log:
        forward = f"{LOOPBACK}:0:{LOOPBACK}:{local_port}"
        proc = subprocess.Popen(SSH + ["-nN", "-o", "ExitOnForwardFailure=yes", "-R",
                                      forward, relay], stderr=log)
        port = None
        try:
            deadline = time.monotonic() + 25
            while time.monotonic() < deadline:
                note = os.pread(log.fileno(), 8192, 0)
                match = re.search(rb"Allocated port (\d+) for remote forward", note)
                if match:
                    port = int(match[1])
                    break
                if proc.poll() is not None:
                    raise ConnectionError("SSH forwarding failed: " + note.decode(errors="replace")[-350:])
                time.sleep(.1)
            require(port, "SSH did not report a forward")
            require(bindings(relay, port) == [f"{LOOPBACK}:{port}"], "Relay must be loopback only")
            yield port
        finally:
            try:
                stop(proc)
                if port:
                    require(not bindings(relay, port), "Listener still present")
            except (ValueError, OSError, subprocess.SubprocessError) as exc:
                attempt["cleanup"] = f"Confirm relay cleanup for port {port}: {exc}"
                print(attempt["cleanup"], file=sys.stderr)


def transfer(args, attempt):
    sending = args.direction == "send"
    local = file_path(args.source if sending else args.destination)
    remote = args.destination if sending else args.source
    if sending:
        regular(local)
    ctx, certificate = server_identity()
    token = secrets.token_bytes(32)
    with socket.create_server((LOOPBACK, 0)) as listener, \
            tunnel(args.relay, listener.getsockname()[1], attempt) as port:
        interpreter = "py -3" if args.platform == "windows" else "python3"
        command = SSH + ["-o", "ClearAllForwardings=yes", args.peer, interpreter + " -I -u -X utf8 -"]
        # Fixed interpreter command. Paths and temporary credentials travel on stdin.
        params = (args.direction, remote, args.socks_port, port, certificate, token)
        script = Path(__file__).read_bytes() + b"\npeer(*" + ascii(params).encode() + b")\n"
        proc = subprocess.Popen(command, stdin=subprocess.PIPE)
        try:
            with proc.stdin:
                proc.stdin.write(script)
            listener.settimeout(1)
            limit = time.monotonic() + 60
            while time.monotonic() < limit:
                try:
                    raw, _ = listener.accept()
                    break
                except socket.timeout:
                    if proc.poll() is not None:
                        raise ConnectionError("Peer did not connect")
            else:
                raise TimeoutError("Timed out waiting for peer")
            with raw:
                raw.settimeout(25)
                with ctx.wrap_socket(raw, server_side=True) as conn:
                    require(secrets.compare_digest(read_exact(conn, 32), token), "Unexpected peer")
                    conn.settimeout(600)
                    action = send_file if sending else receive_file
                    return action(conn, local, attempt)
        except (ConnectionError, ssl.SSLEOFError):
            try:
                if proc.wait(timeout=5) == 3:
                    raise ValueError("Peer refused transfer")
            except subprocess.TimeoutExpired:
                pass
            raise
        finally:
            stop(proc)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("direction", choices=["send", "receive"])
    parser.add_argument("--peer", required=True, help="SSH alias of the remote computer")
    parser.add_argument("--relay", required=True, help="SSH alias of the Hysteria server")
    parser.add_argument("--socks-port", required=True, type=int)
    parser.add_argument("--platform", required=True, choices=["windows", "linux"])
    parser.add_argument("source")
    parser.add_argument("destination")
    args = parser.parse_args()
    if not all(re.fullmatch(r"[a-zA-Z0-9][a-zA-Z0-9_.-]*", h) for h in (args.relay, args.peer)):
        parser.error("Use SSH host aliases")
    if not 0 < args.socks_port < 65536:
        parser.error("Invalid SOCKS port")
    start = time.monotonic()
    state = {}
    for attempt in range(3):
        try:
            size, checksum, offset = transfer(args, state)
            print(json.dumps(dict(destination=args.destination, bytes=size, sha256=checksum,
                                  resumed_from=offset, seconds=round(time.monotonic() - start, 2),
                                  relay_cleanup="unconfirmed" if "cleanup" in state else "verified"),
                             ensure_ascii=False))
            if "cleanup" in state:
                sys.exit(2)
            return
        except (ConnectionError, TimeoutError, socket.timeout, ssl.SSLEOFError) as exc:
            if attempt == 2 or "cleanup" in state:
                raise
            print(f"Connection failed ({exc}). Rechecking destination before retry.", file=sys.stderr)
            time.sleep(3)


if __name__ == "__main__" and sys.argv[0] != "-":
    try:
        main()
    except (OSError, ValueError, subprocess.SubprocessError) as error:
        sys.exit(str(error))
