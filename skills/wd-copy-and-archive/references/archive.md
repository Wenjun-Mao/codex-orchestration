# Archiving and restoring on WD

## Decide whether packing helps

For many small files, a few larger transfers can save time even if compression
saves very few bytes. For a large or mixed collection, sample representative
files across types and sizes. Compare copying directly, bundling with tar,
and compressing the tar stream with Zstandard. Start with `zstd -3 -T4`.

Estimate total time using the actual bottleneck. Include packing, writing,
reading back, verifying and any extraction needed for immediate use. Prefer
the simpler choice when the difference is small. Skip recompressing ordinary
movies and compressed archives. Never transcode media to shrink a transfer.

## Make a recoverable archive

1. Inventory the selected files before packing. Record relative paths, sizes
   and SHA-256, plus any required timestamps, permissions and link targets.
   Preserve the source inventory separately. Check for files still in use,
   private state and dependencies outside the selection.
2. Group related files so each group can be restored on its own. Keep hard
   links together and preserve them in tar. Record symlinks without following
   them. Flag external dependencies. Keep the index and recovery instructions
   readable alongside the archives. Include the assets needed by any pages
   the owner wants to open directly. Reuse the project's existing format
   when it already supports these checks.
3. Stage one group at a time on the Mac. If using compression, stream tar
   into Zstandard and check both commands. Copy to a new temporary name on
   WD. On interruption, recheck the mount and resume from verified groups.
   When cleaning up staging files, remove only those created by this operation.
4. Close and reopen the WD copy. Compare its SHA-256 with the local archive
   and verify decoded members against the source inventory. Test extraction
   into a fresh local directory, including a shared file when relevant.
   Publish only verified groups. Keep enough information to restore them
   without the original checkout.

## Restore and release space

Find the requested group in the index. Check the archive hash before
extraction. Reject absolute paths, traversal, unsafe links and special devices.
Extract into an empty private directory, then compare the requested files
with the original inventory. Check a representative use such as opening
a report or playing a linked clip with the original paths unavailable.

If local removal was explicitly requested, first verify every item to be
removed against the WD recovery copy. Recheck that the sources are unchanged
and that needed work remains usable with WD disconnected. Keep changed,
unverified or still-needed files. Report what remains and the space actually
recovered.
