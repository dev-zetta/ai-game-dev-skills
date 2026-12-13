---
name: ssd-storage-conservation
description: Prevent SSD wearout (TBW write amplification) and disk-space bloat across game builds, asset converters, Electron/Wine smokes, Ghidra audits, and release packaging. Use when writing build or packaging scripts, routing disk-backed TMPDIR scratch, staging large worlds or prefixes on Btrfs/APFS, pruning old hashed outputs, or auditing multi-GB workspace growth.
license: MIT
---

# SSD wearout and storage conservation

Game reimplementations, asset converters, desktop packagers, and automated playtest harnesses can easily write hundreds of gigabytes of redundant NAND flash traffic (TBW) and leak multi-gigabyte scratch trees when `/tmp` is routed to disk. Treat SSD write avoidance and bounded scratch lifecycles as first-class engineering invariants across every project.

## When to use

- Writing or reviewing build scripts, bundler pipelines, asset converters, or desktop release packagers (`AppImage`, `.tar.gz`, `.zip`, Docker build contexts).
- Routing `TMPDIR` / `TMP` / `TEMP` / `java.io.tmpdir` away from RAM-backed `tmpfs` onto a disk-backed scratch root (`local-tmp/`, `temp/`).
- Launching automated Electron/Chromium `--user-data-dir` smokes, isolated Wine prefixes, headless Ghidra queries, or world-import test fixtures.
- Auditing why a project workspace grew by tens or hundreds of gigabytes, reclaiming disk space safely, or archiving bulky historical receipts to an external volume.

## Core rules

### 1. Eliminate SSD write amplification in builds and converters

- **Skip redundant writes (`writeFileIfChanged`)**: Never unconditionally overwrite unchanged build, bundle, or converted-asset files on every `build` or `pretest` run. Stat and compare existing file bytes (or content SHA-256) in memory first; reading warm page cache causes **zero SSD NAND writes**, whereas `writeFile` allocates fresh CoW extents and burns TBW on every run.
- **Prune superseded content-addressed outputs**: When emitting content-hashed filenames (`<script>.<hash16>.cjs`, chunk bundles, hashed source snapshots) for atomic rollback safety, swap the manifest atomically (`writeFile` temp + `rename`) and immediately delete unreferenced historical hashes from the output directories. Clean up newly written candidate files in `catch` blocks if validation fails before the manifest swap.
- **Emit compact test receipts**: Never dump 50–100 MB uncompressed world/checkpoint JSON files per test iteration. Assert bounded scalar projections in memory, retain compact summary JSON receipts, and compress unavoidable large diagnostic traces with `zstd`.

### 2. Reuse immutable inputs and stage writable trees via CoW reflinks

- **Single immutable source copy**: Keep one verified local copy of retail game installations, pre-analyzed Ghidra databases (`.gpr` / `.rep`), ML voice/vision weights, and package caches. Query Ghidra databases in place with `-readOnly -noanalysis` instead of cloning `.rep` directories per audit.
- **Use copy-on-write reflinks (`FICLONE`)**: On Btrfs, APFS, and XFS (`reflink=1`), always pass CoW clone flags when staging writable trees (`AppDir`, Electron runtime bundles, isolated world/save copies):
  - **Node.js**: `await fs.cp(src, dst, { recursive: true, mode: fs.constants.COPYFILE_FICLONE })` and `await fs.copyFile(src, dst, fs.constants.COPYFILE_FICLONE)`. Note that Node's `fs.cp` does **not** use `COPYFILE_FICLONE` unless `mode` is explicitly supplied.
  - **Shell / CLI**: `cp -a --reflink=auto src dst` (or `--reflink=always` when silent fallback to a multi-GB physical copy must fail fast).
- **Never hard-link mutable targets**: Do not hard-link files that a build step or test may mutate in place or `chmod`.

### 3. Bound disk-backed scratch (`TMPDIR`) and browser/Electron profiles

- **Per-run directory + deterministic teardown**: When `TMPDIR` points to an SSD directory instead of RAM `tmpfs`, OS reboot cleanup no longer happens. Every test, packager, and smoke runner must create its own `mkdtemp` subdirectory and remove it in `finally` or `process.once('exit')` after child processes terminate.
- **Clean Electron/Chromium smoke profiles**: Automated Electron runs that call `app.setPath('userData', fs.mkdtempSync(...))` leak several megabytes of Chromium cache/socket state per invocation unless paired with an exit cleanup hook.
- **Throttled TTL garbage collection**: Disk-backed `TMPDIR` wrappers (`with-local-tmp`, `with_disk_tmp`) should run a time-budgeted stale-entry sweep (for example at most once every 6 hours on the outermost invocation, deleting scratch/log entries older than 24 hours) plus expose an explicit `--clean` command so `SIGKILL`ed or timed-out runs cannot accumulate silently.

### 4. Audit references and verify archives before deleting history

- **Scan code and docs before deleting local data**: Before removing versioned worlds, workshops, snapshots, or runtime folders under ignored data directories (`local-data/`, `.tools/`, `out/`), check active code, tests, and pipeline manifests for basename references so live fixtures are never broken.
- **Verify external archives before local removal**: Offload bulky historical test results, superseded packages, or raw research captures to the approved archive volume as `.tar.zst` bundles accompanied by `SHA256SUMS` and a JSON receipt. Test archive integrity (`zstd -t` and SHA-256 readback) before unlinking local originals.
- **Symlinked archive caveats**: If replacing an archived directory with a symlink, remember that tools enforcing `realpath(dir) === dir` will reject symlinks, and `.gitignore` trailing-slash rules (`out/`) do not match a symlink named `out` (add `/out` to `.git/info/exclude`).

## Workspace bloat audit workflow

1. **Check filesystem type and capacity**: Run `df -hT <workspace>` and `stat -f <workspace>` to confirm free headroom and whether Btrfs/APFS/XFS reflinks are available.
2. **Locate top-level consumers without thrashing I/O**: Measure top-level folders first, inspect directory entry counts (`os.scandir`) to spot 10k–100k file accumulations (unpruned hashed builds, logs, JSON dumps), and rank top subdirectories.
3. **Check live processes and code references**: Verify no running game, Electron, Wine, or Ghidra process owns open files in scratch, and scan source/test files for directory basenames before classifying folders as disposable vs. active fixtures vs. archivable history.
4. **Fix the write generator first, then clean**: Patch the script or harness that leaked scratch or rewrote unchanged outputs before purging old files so the bloat does not recur.

## References

- Read [references/reflinks-idempotent-builds-and-scratch.md](references/reflinks-idempotent-builds-and-scratch.md) for drop-in Node.js/TypeScript, Python, and Bash implementations of idempotent file writes, manifest-driven hash pruning, `COPYFILE_FICLONE` staging, Electron `userData` cleanup, throttled TTL scratch GC, and verified `.tar.zst` archiving.
