---
name: hysteria-transfer
description: Send or receive one file between this Mac and a Windows or Linux machine through its existing Hysteria connection. Resume interrupted copies and verify the destination with SHA-256.
---

# Hysteria Transfer

Use this skill for an explicitly requested copy. Keep the source intact.
If the user is only asking about feasibility or speed, answer before taking
any transfer action.

## Resolve the request

Identify the direction, file and computer from the latest request. Use the
original filename in the receiving user's existing Downloads folder unless
the user specifies another location. Resolve both paths on their respective
machines. Ask only about missing or ambiguous choices.

Find the private fleet playbook at `docs/operations/README.md` in the local
`hysteria2` checkout under the user's projects directory. Match the peer and
its relay to existing SSH aliases. Check the peer's identity and OS over
trusted SSH and confirm which loopback SOCKS5 port its Hysteria client owns.
Device records can be stale. Keep host details and credentials private.

Use the existing route. If access or the proxy is unavailable, report the
specific blocker. Do not change VPN settings, install services, weaken host
verification or switch to a public file link.

## Copy and verify

Run [the bundled helper](scripts/transfer.py) on the Mac. Use `send` for
Mac → peer and `receive` for peer → Mac. Pass the source first in both
directions. Quote paths literally, including spaces and non-ASCII names.

```sh
caffeinate -i python3 "$skill_dir/scripts/transfer.py" "$direction" \
  --peer "$peer" --platform "$platform" --relay "$relay" \
  --socks-port "$port" "$source_file" "$destination_file"
```

Set `skill_dir` to the directory containing this file. Use `windows` or
`linux` for the peer platform and absolute paths including filenames.
The helper uses Python 3.9+, OpenSSH and OpenSSL with `-addext` on the Mac,
`ss` on the Linux relay and `py -3` or `python3` on the peer. Use regular
files in trusted directories. Mac and Linux destinations require hard links.

The peer connects through Hysteria to a temporary loopback SSH forward.
The file streams over TLS without staging a copy on the relay. The helper
checks space, verifies any partial prefix, compares the finished SHA-256
and publishes the verified file without replacing an existing one.

Stay with the transfer. For long copies, report meaningful progress and an
ETA from the measured rate. If SSH drops, check the destination and any
active copy before retrying. The helper makes up to three attempts for
connection failures. Rerunning the same command reuses a verified partial
or recognizes an identical complete file. Preserve conflicting files and
stop on a verification failure.

Report the destination, size and verification result. Exit code 2 with a
verified file receipt means relay cleanup still needs checking. Verify that
specific port over SSH before retrying anything. Never stop an unrelated
listener or remove another transfer's partial file.
