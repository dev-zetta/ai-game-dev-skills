# Reflinks, Idempotent Builds, and Bounded Scratch Patterns

## 1. Idempotent build writes + old-hash pruning (Node.js / TypeScript)

Skip `fs.writeFile` when the target already has identical bytes (zero NAND writes on warm rebuilds), clean up newly created candidate files if validation fails mid-build, and prune superseded content-addressed outputs after atomically swapping `manifest.json`:

```ts
import * as fs from 'node:fs/promises'
import * as path from 'node:path'

export async function writeFileIfChanged(
  target: string,
  contents: Uint8Array,
  createdInRun?: Set<string>,
): Promise<boolean> {
  try {
    const info = await fs.stat(target)
    if (info.isFile() && info.size === contents.byteLength) {
      const existing = await fs.readFile(target)
      if (existing.equals(contents)) return false
    }
  } catch (error) {
    if ((error as NodeJS.ErrnoException).code !== 'ENOENT') throw error
    await fs.mkdir(path.dirname(target), { recursive: true })
    await fs.writeFile(target, contents)
    createdInRun?.add(target)
    return true
  }
  await fs.writeFile(target, contents)
  return true
}

export async function pruneUnreferencedOutputs(
  directory: string,
  retainedAbsolutePaths: ReadonlySet<string>,
): Promise<boolean> {
  let entries: import('node:fs').Dirent[]
  try {
    entries = await fs.readdir(directory, { withFileTypes: true })
  } catch (error) {
    if ((error as NodeJS.ErrnoException).code === 'ENOENT') return true
    throw error
  }
  let empty = true
  for (const entry of entries) {
    const full = path.join(directory, entry.name)
    if (entry.isDirectory() && !entry.isSymbolicLink()) {
      const childEmpty = await pruneUnreferencedOutputs(full, retainedAbsolutePaths)
      if (childEmpty) await fs.rmdir(full).catch(() => { empty = false })
      else empty = false
    } else if (!retainedAbsolutePaths.has(full)) {
      await fs.rm(full, { force: true })
    } else {
      empty = false
    }
  }
  return empty
}
```

## 2. Copy-on-write reflink staging (`COPYFILE_FICLONE`)

Node.js `fs.cp` defaults to full byte-copying unless `mode: constants.COPYFILE_FICLONE` is passed. `COPYFILE_FICLONE` uses `ioctl(FICLONE)` on Btrfs/XFS/APFS (sharing extents with near-zero SSD writes) and falls back cleanly on filesystems without reflink support:

```ts
import { constants } from 'node:fs'
import { cp, mkdir } from 'node:fs/promises'
import path from 'node:path'

export async function cloneTree(from: string, to: string): Promise<void> {
  await mkdir(path.dirname(to), { recursive: true })
  await cp(from, to, {
    recursive: true,
    dereference: true,
    mode: constants.COPYFILE_FICLONE,
    filter: source => !source.endsWith('.map'),
  })
}
```

In Bash packaging scripts:

```bash
# Automatic CoW reflink when supported, standard copy otherwise:
cp -a --reflink=auto ./source-tree ./stage-tree

# Fail fast instead of silently writing multi-GB copies on a Btrfs volume:
cp -a --reflink=always ./immutable-world ./run-scratch/world
```

## 3. Automated Electron smoke `userData` cleanup

```ts
if (automatedSmoke) {
  const smokeUserData = fs.mkdtempSync(path.join(os.tmpdir(), 'app-electron-smoke-'))
  app.setPath('userData', smokeUserData)
  process.once('exit', () => {
    try {
      fs.rmSync(smokeUserData, { recursive: true, force: true })
    } catch {}
  })
}
```

## 4. Throttled, time-budgeted TTL garbage collection for disk-backed `TMPDIR`

When a launcher redirects `TMPDIR` from RAM `tmpfs` to `<repo>/local-tmp/scratch`, prevent multi-month accumulation without slowing down nested commands:

```ts
function purgeDirectoryChildren(directory: string, maxAgeMs = 0, deadlineMs = Infinity): number {
  if (!fs.existsSync(directory) || Date.now() >= deadlineMs) return 0
  const stat = fs.lstatSync(directory)
  if (!stat.isDirectory() || stat.isSymbolicLink()) return 0
  const cutoff = Date.now() - maxAgeMs
  let removed = 0
  for (const entry of fs.readdirSync(directory, { withFileTypes: true })) {
    if (Date.now() >= deadlineMs) break
    const target = path.join(directory, entry.name)
    try {
      if (maxAgeMs > 0 && fs.lstatSync(target).mtimeMs > cutoff) continue
      fs.rmSync(target, { recursive: true, force: true })
    } catch {}
  }
  return removed
}

function maybeSweepStaleScratch(temporaryRoot: string, dirs: readonly string[]): void {
  if (process.env.LOCAL_TMP_ACTIVE === '1') return
  const ttlHours = Number(process.env.SCRATCH_TTL_HOURS ?? '24')
  if (!Number.isFinite(ttlHours) || ttlHours <= 0) return
  const marker = path.join(temporaryRoot, '.last-gc')
  try {
    if (Date.now() - fs.statSync(marker).mtimeMs < 6 * 3600_000) return
  } catch {}
  try {
    fs.writeFileSync(marker, new Date().toISOString() + '\n', { mode: 0o600 })
    const deadlineMs = Date.now() + 400
    for (const dir of dirs) {
      purgeDirectoryChildren(dir, ttlHours * 3600_000, deadlineMs)
      if (Date.now() >= deadlineMs) break
    }
  } catch {}
}
```

## 5. Checksum-verified `.tar.zst` archive offloading

Before deleting bulky historical test dumps or superseded world/package trees, archive them to the external archive volume and verify both stream decompression and SHA-256:

```bash
mkdir -p /mnt/archive/Project-archive/2026-12-13-cleanup

tar -C /path/to/repo -cf - local-data/old-batch \
  | zstd -T0 -3 -o /mnt/archive/Project-archive/2026-12-13-cleanup/old-batch.tar.zst

sha256sum /mnt/archive/Project-archive/2026-12-13-cleanup/old-batch.tar.zst \
  > /mnt/archive/Project-archive/2026-12-13-cleanup/SHA256SUMS

# Mandatory verification gate before removing local originals:
zstd -tq /mnt/archive/Project-archive/2026-12-13-cleanup/old-batch.tar.zst
sha256sum -c /mnt/archive/Project-archive/2026-12-13-cleanup/SHA256SUMS
```
