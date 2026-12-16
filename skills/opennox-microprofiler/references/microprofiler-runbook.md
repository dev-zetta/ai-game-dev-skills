# OpenNox MicroProfiler Runbook

All commands must run from the OpenNox repository root under project-local temp storage (`node tools/with-project-tmp.mjs` or `python3 tools/run-extra-life-check.py`). Never pass `/tmp/...` output paths — store traces and reports under `temp/tmp/` (or `temp/`).

## 1. Automated Server & Desktop Profiling (`npm run capture:profile`)

```bash
# Headless server simulation & campaign/combat workload capture (writes .trace.json + .html + analysis JSON)
python3 tools/run-extra-life-check.py extra-life-microprofile-server-20261213 \
  npm run capture:profile -- \
  --mode server \
  --map con01a \
  --ticks 300 \
  --out-dir temp/tmp/profile-con01a-20261213

# Live Electron desktop multi-lane capture (renderer + asset workers + Solo authority + Electron host)
python3 tools/run-extra-life-check.py extra-life-microprofile-desktop-pixi-20261213 \
  npm run capture:profile -- \
  --mode desktop \
  --backend pixi \
  --duration-ms 5000 \
  --out-dir temp/tmp/profile-desktop-pixi-20261213

# Re-analyze any saved Chrome/Perfetto trace JSON (human-readable summary or --json)
node tools/with-project-tmp.mjs npm run analyze:profile -- \
  temp/tmp/profile-con01a-20261213/capture.trace.json
node tools/with-project-tmp.mjs npm run analyze:profile -- \
  temp/tmp/profile-con01a-20261213/capture.trace.json --json
```

## 2. Standalone Dedicated Server Timed Capture

`packages/server/src/index.ts` supports built-in timed MicroProfiler export via CLI flags or environment variables:

```bash
node tools/with-project-tmp.mjs node --import tsx \
  --experimental-vm-modules --experimental-transform-types \
  packages/server/src/index.ts \
  --profile-output temp/tmp/server-profile \
  --profile-delay 2 \
  --profile-duration 10
```

Environment equivalents:
- `OPENNOX_PROFILE_OUTPUT=temp/tmp/server-profile`
- `OPENNOX_PROFILE_DELAY_MS=2000`
- `OPENNOX_PROFILE_DURATION_MS=10000`

When the capture duration elapses, the server freezes `authorityLane`, writes `capture.trace.json` and `capture.html` atomically via `writeProfilePair`, and logs the output paths.

## 3. Interactive In-Game Overlay (`Ctrl+F6`)

The framework-agnostic `@zetta-app/microprofiler/ui` overlay is mounted in the Electron renderer (`hidden` by default so zero developer chrome appears in normal or release gameplay until toggled):

| Shortcut / Control | Action |
| --- | --- |
| `Ctrl+F6` | Toggle `OpenNox MicroProfiler` overlay (`Timeline`, `Timers`, `Counters`, `Logs`) |
| `Ctrl+P` | Freeze / resume coordinated capture across `renderer`, `asset-worker-*`, `authority`, and `host` |
| `2 s` / `5 s` / `10 s` / `30 s` | Clear buffers, record for exact window, and auto-freeze |
| `Save HTML + Trace` | Off-thread Worker export (`saveDesktopProfile`) writing `capture.html` + `capture.trace.json` under `OPENNOX_PROFILE_DIR` (if set) or `<userData>/profiles/` |
| `Escape` | Close overlay and stop/release capture buffers on all lanes |

## 4. Programmatic Renderer Bridge (`window.__OPENNOX_MICROPROFILER__`)

For headless/automated Electron scripts that measure quiet closed-panel workloads without opening the DOM overlay:

- `await window.__OPENNOX_MICROPROFILER__.start()` — clock-align and start `renderer`, active `AssetWorkerPool` workers, `authority` (Solo or Hosted server child), and `host` (`HostMicroProfiler`) without opening the UI panel.
- `await window.__OPENNOX_MICROPROFILER__.clear()` — clear all attached lane buffers.
- `await window.__OPENNOX_MICROPROFILER__.snapshot(freeze?)` — collect coordinated `ProfilerSnapshot` (`freeze = true` pauses all lanes cleanly).
- `await window.__OPENNOX_MICROPROFILER__.analyze(freeze?)` — return `TraceAnalysisReport` (`worstFrames`, `dominantTimers`, `counterPeaks`, `warningsAndErrors`, `profilerOverhead`).
- `await window.__OPENNOX_MICROPROFILER__.save()` — freeze and write `capture.html` + `capture.trace.json` via Electron host `saveDesktopProfile`.
- `await window.__OPENNOX_MICROPROFILER__.stop()` — stop recording and release ring buffers across all lanes.

## 5. Overhead & Hygiene Gates

- **Inactive / closed-panel overhead:** `ProfileLane` checks a single private `#recording` boolean and allocates no ring buffers while inactive; active closed-panel self-time must stay `<= 0.25 ms` p95.
- **Bounded string interning:** Never pass template strings with entity IDs, coordinates, or tick numbers into `category` or `name` (pass dynamic metadata only in optional `fields` when debugging, or record numeric series via `counter()`).
- **Perfetto / Chrome Tracing:** Any exported `capture.trace.json` opens directly in `https://ui.perfetto.dev/` or `chrome://tracing`, and `capture.html` opens offline in any browser with zero network requests.
