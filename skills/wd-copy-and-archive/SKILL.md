---
name: wd-copy-and-archive
description: Locate the owner's WD My Cloud share on this Mac, copy files for direct use, or archive and restore project material with verification. Choose lossless compression when it saves time.
---

# WD · Copy, Archive & Restore

Use the action the owner requested. For a location or feasibility question,
return the path or recommendation without writing anything. Copy by default.
An archive request alone never authorizes deleting originals or retiring a service.

## Find the right folder

Read the private `~/.config/wd-storage.json` on this Mac. Match its `server`
and `share` to one live SMB mount in `/sbin/mount -t smbfs`. Use the actual
mount point, which can change when Finder reconnects. Check that its
`projects` folder exists there and stays on the mounted filesystem. Never
create a substitute under `/Volumes` or follow a link out of the share.

Use the existing project folder under that root, preserving its spelling
and layout. For a new project, default to its name. Honor a more specific
destination. Resolve ambiguity from project records before asking the owner.
If the share disconnects, stop and ask the owner to reconnect it in Finder.
If the mapping is missing or differs, confirm the intended share before writing.

## Choose the simplest copy

- **Open or play directly.** Keep usable files and their relative links intact.
  Copy a movie, ZIP or other already compressed file as it is.
- **Archive for later.** Follow the [archive guide](references/archive.md).
  Bundle small files when that saves time. Sample uncertain material and
  compress only when the overall job is likely to finish sooner.
- **Restore.** Use the same guide to retrieve just the requested material
  into a fresh folder. Preserve the WD copy and existing working files.

## Verify and report

Check available space on the receiving volume and any local staging disk.
Use a fresh temporary name and verify the destination by reading it back.
For direct copies, compare sizes and SHA-256 with the source. Recheck the
mount and source before publishing under the final name. Reuse a verified
identical copy. Never overwrite a conflicting file.

Handle routine checks yourself. For a long transfer, report progress and
an estimate based on observed throughput. Finish with a link to the actual
destination, what was verified and any remaining limits. Keep the source
unless the owner explicitly authorized removal and recovery has passed.
