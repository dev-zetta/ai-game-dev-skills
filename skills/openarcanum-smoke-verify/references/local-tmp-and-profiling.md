# OpenArcanum `local-tmp`, Single-Case Test Isolation & Profiling Commands

All commands run from the `OpenArcanum` repository root.

## 1. Standard Build & Focused Single-Case Regressions

```sh
# Production build & typecheck routed through local-tmp and prlimit ceilings
npm run local -- npm run build

# Run a single named test case in a fresh Node process with focused V8 caps
node scripts/with-local-tmp.mts node \
  --max-old-space-size=512 --max-semi-space-size=8 \
  --test --test-name-pattern="<exact case pattern>" \
  @openarcanum/agate/tests/<suite>.test.cts
```

Always run the following multi-world / genuine-map suites **one named case per fresh Node process** (ending each process to release fixture and bundle graphs):
- `authority-original-nearby-actors.test.cts`
- `authority-runtime-references.test.cts`
- `original-pc-motion-content.test.cts`
- `authority-source-ground-planning-image.test.cts`
- `authority-source-ground-order.test.cts`
- `authority-spatial-journal.test.cts`
- `authority-source-technical-degrees.test.cts`
- Client suites that bundle `ClientEngine` via `esbuild` (run one file per process, sequentially, never combined under `--test-isolation=none`).

Note: Full 3,400+-entity original-data scene loads use the launcher's standard `8 GiB` `VmData` ceiling (Node reserves ~512 MiB of mostly nonresident JIT address space) while still keeping `--max-old-space-size=512 --max-semi-space-size=8`.

## 2. Three-Lane MicroProfiler (`docs/MICROPROFILER.md`)

### Interactive Desktop Client
- Press **Ctrl+F6** in Electron to open the rolling 30-second capture, **2 s / 5 s / 10 s / 30 s** for fixed windows, **Ctrl+P** to freeze/resume, **Save HTML + Trace** for offline HTML + Perfetto JSON export, and **Escape** to close and release capture buffers.

### Standalone Authority Capture & Trace Analysis
```sh
npm run local -- node @openarcanum/agate/dist/authority.cjs \
  --data-path examples/travel-workshop/data --map-id 'Travel camp' \
  --profile-output local-data/test-results/profile --profile-duration 10

npm run analyze:profile -- --json \
  "local-data/test-results/profile/<CAPTURE_DIRECTORY>/capture.trace.json"
```

### Automated Desktop Route Benchmark (Panel Closed vs. `--microprofiler`)
Run baseline/candidate pairs sequentially on identical world data, seeds, and memory caps:

```sh
# 1. Closed-panel wall-clock route receipt
npm run benchmark:alpha-desktop -- --campaign --melee --melee-seed 92 \
  --travel-restart --xvfb \
  --data local-data/test-results/<world-dir>/melee-world \
  --out local-data/test-results/perf/closed.json

# 2. Coordinated 3-lane trace capture (Walk, melee, travel, fresh-process load)
npm run benchmark:alpha-desktop -- --campaign --melee --melee-seed 92 \
  --travel-restart --microprofiler --xvfb \
  --data local-data/test-results/<world-dir>/melee-world \
  --out local-data/test-results/perf/microprofiler.json
```

## 3. Clean-Profile Linux AppImage Verification (`docs/LINUX_ALPHA_PACKAGE.md`)

Build or verify `SHA256SUMS`, import into an isolated fresh XDG root without FUSE (`APPIMAGE_EXTRACT_AND_RUN=1`), and verify the two-session route + fresh-process checkpoint reload under Xvfb:

```sh
# Optional Docker build from HEAD
bash packaging/linux/build-appimage.sh local-data/linux-alpha

# Clean XDG profile offline import + two-session desktop verification
profile_root="$PWD/local-tmp/appimage-profile-check"
mkdir -p "$profile_root"/{data,cache,config,state}

TMPDIR="$PWD/local-tmp" \
XDG_DATA_HOME="$profile_root/data" \
XDG_CACHE_HOME="$profile_root/cache" \
XDG_CONFIG_HOME="$profile_root/config" \
XDG_STATE_HOME="$profile_root/state" \
APPIMAGE_EXTRACT_AND_RUN=1 \
  "$image" import --game "$arcanum" --melee-content "$melee_content" --dagger-content "$dagger_content"

node scripts/with-local-tmp.mts node --max-old-space-size=512 --max-semi-space-size=8 \
  scripts/verify-alpha-package-desktop.mts \
  --appimage "$image" \
  --profile-root "$profile_root" \
  --out local-data/test-results/linux-appimage-verify \
  --xvfb
```

Clean disposable `local-tmp/appimage-profile-check` directories after archiving receipts in `local-data/test-results/`.
