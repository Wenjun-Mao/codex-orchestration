"""File protocol shared by the Mac and the peer. Sent verbatim over trusted SSH."""

import hashlib
import os
from pathlib import Path
import shutil
import socket
import ssl
import stat
import sys
import time

LOOPBACK = "127.0.0.1"
BLOCK = 256 * 1024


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


def phase(attempt, name):
    # Only the initiating Mac measures elapsed time, whichever way the file goes.
    if attempt is not None and "phase" in attempt:
        attempt["phase"](name)


def send_file(conn, path, attempt=None):
    phase(attempt, "verification")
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
        if left:
            phase(attempt, "data")
        while left:
            block = source.read(min(left, BLOCK))
            require(block, "Source shortened")
            conn.sendall(block)
            left -= len(block)
        unchanged(path, initial)
        conn.sendall(b"OK")
        if size > offset:
            # A completed sendall can still leave payload buffered in the tunnel.
            require(read_exact(conn, 1) == b"D", "Missing end of payload")
            phase(attempt, "verification")
        require(read_exact(conn, 32, verifying=True) == checksum, "Missing destination verification")
    return size, checksum.hex(), offset


def lock_partial(stream):
    if os.name == "nt":
        import msvcrt
        msvcrt.locking(stream.fileno(), msvcrt.LK_NBLCK, 1)
    else:
        import fcntl
        fcntl.flock(stream, fcntl.LOCK_EX | fcntl.LOCK_NB)


def save(conn, dest, size, checksum, attempt):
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
        if done < size:
            phase(attempt, "data")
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
        if size > offset:
            conn.sendall(b"D")
            phase(attempt, "verification")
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
    phase(attempt, "verification")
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
        offset, verified = save(conn, path, size, checksum, attempt)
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
        transient = isinstance(exc, (ConnectionError, TimeoutError, socket.timeout, ssl.SSLEOFError))
        sys.exit(1 if transient else 3)
