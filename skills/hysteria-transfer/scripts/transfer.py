#!/usr/bin/env python3
"""Copy one file via an existing SSH relay and a peer's Hysteria SOCKS5 listener."""

import argparse
import contextlib
import json
from pathlib import Path
import re
import secrets
import socket
import ssl
import subprocess
import sys
import tempfile
import time

from transfer_peer import (LOOPBACK, file_path, phase, read_exact, receive_file, regular,
                           require, send_file)

SSH = ["ssh", "-T", "-o", "BatchMode=yes", "-o", "StrictHostKeyChecking=yes",
       "-o", "ControlMaster=no", "-o", "ControlPath=none", "-o", "ConnectTimeout=15",
       "-o", "ServerAliveInterval=15", "-o", "ServerAliveCountMax=3"]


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


def stop(proc):
    if proc.poll() is None:
        proc.terminate()
        try:
            proc.wait(timeout=5)
        except subprocess.TimeoutExpired:
            proc.kill()
            proc.wait(timeout=5)


def listener_query(port):
    return f"ss -H -ltn 'sport = :{port}'"


def addresses(report):
    result = []
    for line in report.splitlines():
        fields = line.split()
        require(len(fields) >= 4 and fields[0] == "LISTEN", "Unexpected relay listener report")
        result.append(fields[3])
    return result


def bindings(relay, port):
    # A short SSH outage during cleanup must not restart a verified file copy.
    command = SSH + ["-n", "-o", "ClearAllForwardings=yes", relay, listener_query(port)]
    try:
        result = subprocess.check_output(command, timeout=25, text=True)
    except (subprocess.CalledProcessError, subprocess.TimeoutExpired) as exc:
        if isinstance(exc, subprocess.CalledProcessError) and exc.returncode != 255:
            raise
        time.sleep(2)
        result = subprocess.check_output(command, timeout=25, text=True)
    return addresses(result)


def cleanup(proc, attempt, relay=None, port=None):
    phase(attempt, "cleanup")
    try:
        with contextlib.closing(proc.stdin):
            stop(proc)
        if relay:
            require(not bindings(relay, port), "Listener still present")
    except (ValueError, OSError, subprocess.SubprocessError) as exc:
        target = f"relay port {port}" if relay else f"peer SSH process {proc.pid}"
        attempt["cleanup"] = f"Confirm cleanup of {target}: {exc}"
        with contextlib.suppress(OSError):
            print(attempt["cleanup"], file=sys.stderr)


def wait_for_forward(proc, report, errors, port):
    deadline = time.monotonic() + 25
    while time.monotonic() < deadline:
        if proc.poll() is not None:
            errors.seek(0)
            message = errors.read().decode(errors="replace")[-350:].strip()
            if "timed out" in message.lower():
                raise TimeoutError(message)
            if proc.returncode == 255 and re.search(r"connection (closed|reset)", message, re.I):
                raise ConnectionError(message)
            raise ValueError(f"SSH forwarding failed: {message or proc.returncode}")
        output = report.read_text()
        if output.endswith("READY\n"):
            bound = addresses(output.removesuffix("READY\n"))
            require(bound == [f"{LOOPBACK}:{port}"], "Relay must be loopback only")
            return
        time.sleep(.1)
    raise TimeoutError("SSH did not report a forward")


@contextlib.contextmanager
def tunnel(relay, local_port, attempt):
    # Pick the port before launching SSH so a lost readiness message still
    # leaves us an exact listener to check. Never terminate a listener by port.
    port = 49152 + secrets.randbelow(16384)
    forward = f"{LOOPBACK}:{port}:{LOOPBACK}:{local_port}"
    # Keep the remote session open on stdin after it reports its own binding.
    command = SSH + ["-o", "ExitOnForwardFailure=yes", "-R", forward, relay,
                     listener_query(port) + " && echo READY && read -r stop"]
    with tempfile.TemporaryDirectory() as folder, tempfile.TemporaryFile() as errors:
        report = Path(folder) / "listeners"
        with report.open("wb") as output:
            proc = subprocess.Popen(command, stdin=subprocess.PIPE, stdout=output, stderr=errors)
            try:
                wait_for_forward(proc, report, errors, port)
                yield port
            finally:
                cleanup(proc, attempt, relay, port)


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
        script = Path(__file__).with_name("transfer_peer.py").read_bytes()
        script += b"\npeer(*" + ascii(params).encode() + b")\n"
        proc = subprocess.Popen(command, stdin=subprocess.PIPE, stdout=subprocess.DEVNULL)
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
        except (ConnectionError, TimeoutError, socket.timeout, ssl.SSLEOFError):
            try:
                if proc.wait(timeout=5) == 3:
                    raise ValueError("Peer refused transfer")
            except subprocess.TimeoutExpired:
                pass
            raise
        finally:
            cleanup(proc, attempt)


class Progress:
    def __init__(self, number, start):
        self.number = number
        # Charge everything before this attempt, including backoff, to retries.
        self.current = "retries"
        self.since = start
        self.seconds = dict(setup=0, data=0, verification=0, cleanup=0, retries=0)
        self.phase("setup")

    def phase(self, name):
        if self.current == name:
            return
        now = time.monotonic()
        self.seconds[self.current] += now - self.since
        self.current, self.since = name, now
        if name:
            # A closed progress stream must never prevent SSH cleanup.
            with contextlib.suppress(OSError):
                print(f"Attempt {self.number}/3 · {name}", file=sys.stderr, flush=True)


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
    for number in range(1, 4):
        progress = Progress(number, start)
        state["phase"] = progress.phase
        try:
            size, checksum, offset = transfer(args, state)
        except (ConnectionError, TimeoutError, socket.timeout, ssl.SSLEOFError,
                subprocess.TimeoutExpired) as exc:
            if isinstance(exc, subprocess.TimeoutExpired):
                command = exc.cmd.split() if isinstance(exc.cmd, str) else exc.cmd
                if not command or Path(command[0]).name != "ssh":
                    raise
            if number == 3 or "cleanup" in state:
                raise
            print(f"Connection failed ({exc}). Rechecking destination before retry.", file=sys.stderr)
            time.sleep(3)
            continue

        progress.phase(None)
        timings = {key: round(value, 3) for key, value in progress.seconds.items()}
        receipt = dict(destination=args.destination, bytes=size, sha256=checksum,
                       resumed_from=offset, bytes_transferred=size - offset, attempts=number,
                       seconds=round(time.monotonic() - start, 3), phase_seconds=timings,
                       relay_cleanup="unconfirmed" if "cleanup" in state else "verified")
        print(json.dumps(receipt, ensure_ascii=False))
        if "cleanup" in state:
            sys.exit(2)
        return


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, subprocess.SubprocessError) as error:
        sys.exit(str(error))
