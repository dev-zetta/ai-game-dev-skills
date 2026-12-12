# SBGame MicroProfiler Runbook

Authoritative design doc in the repository: `SBGame/docs/MICROPROFILER.md`.

## 1. Quick Automated Capture & Analysis (`npm run capture:profile`)

Run from `SBGame/` after building `@sbgame/desktop` (`npm run build --workspace @sbgame/desktop`):

```bash
# Multi-stage collision & part-detachment gauntlet on WebGPU + post-run MicroProfiler UI screenshot
npm run capture:profile -- \
  --scenario collision \
  --backend webgpu \
  --trace-out /tmp/sbgame-collision.trace.json \
  --screenshot-out /tmp/sbgame-microprofiler.png

# Include V8 main-thread CPU self/inclusive sampling (started/stopped outside the RAF timing window)
npm run capture:profile -- --scenario collision --backend webgpu --cpu-profile

# Steady-state cruising capture on WebGL2 or WebGPU
npm run capture:profile -- --scenario cruise --duration-ms 10000 --backend webgpu

# Re-analyze any saved Chrome/Perfetto trace JSON (human-readable table or --json)
npm run analyze:profile -- /tmp/sbgame-collision.trace.json
npm run analyze:profile -- /tmp/sbgame-collision.trace.json --json
```

> **Desktop display note:** Launching live Electron with WebGPU/Wayland requires access to the host display socket (`XDG_RUNTIME_DIR` / Wayland or X11). Clean `/tmp/sbgame-*.trace.json` after archiving evidence.

## 2. The 8 Coordinated MicroProfiler Lanes

Each worker retains a lock-free 10-second, `65,536`-event circular buffer with lowest-RTT clock alignment and zero Electron IPC overhead:

| Lane (`context.id`) | Thread Name | What It Measures |
| --- | --- | --- |
| `renderer-main` | `Renderer main` | `Renderer frame`, `Prediction sampling`, `Snapshot and scene presentation`, `Build merged deformable car body`, `Deform car mesh buffers`, `Collision effect and impact`, `Vehicle effects`, `Babylon render`, `Shadow configuration and casters (CPU)`, `Local lights and receivers (CPU)`, `Completed GPU frame query`, `Active mesh evaluation`, `Diagnostics aggregation` |
| `network-worker` | `Network worker` | `receive-server-message`, `decode-and-validate-server-message`, `relay-snapshot-post-message`, `encode-client-message` |
| `prediction-worker` | `Prediction worker` | `sample-presentation`, interpolation, reconciliation, input acknowledgement |
| `simulation-prediction-worker` | `Simulation prediction worker` | `prediction :: replay-seed` (Jolt physics seed restore + fixed-step shadow replay) |
| `asset-worker` | `Asset worker` | ZIP archive reads, decompression, runtime GLB prebatching, image preparation |
| `ambience-particle-worker` | `Ambience particle worker` | Rain/weather particle updates |
| `authority-worker` | `Authority worker` | `Fixed-step scheduling`, `Authoritative simulation step`, `Vehicle forces`, `AI input`, `Jolt step`, `Post-physics corrections and events`, `Snapshot packing`, `Build prediction seed`, `Encode snapshot and seed`, 20 Hz `AI control sample` / `Human control sample`, `authority.race`, `authority.animation` |
| `electron-host` | `Electron main` | Host process CPU/memory counters and lifecycle logs |

## 3. Programmatic Bridge (`window.__SBGAME_DIAGNOSTICS__`)

In unpackaged research builds (or packaged builds started with `--profile`), the renderer exposes `window.__SBGAME_DIAGNOSTICS__`:

- `window.__SBGAME_DIAGNOSTICS__.profilerState()` -> `{ enabled, paused, eventCount, droppedEvents, mismatchedScopes, internedStringCount, captureStartUs, captureEndUs }`
- `await window.__SBGAME_DIAGNOSTICS__.profilerSnapshot()` -> full 8-lane `ProfilerSnapshot` (convert to Chrome/Perfetto trace with `profilerSnapshotToTrace(snapshot)` from `@sbgame/profiler`).
- `window.__SBGAME_DIAGNOSTICS__.latestPerformanceReport()` -> latest 500 ms `GamePerformanceReport` (FPS, frame p95/max, browser long tasks, audio/haptics/remaster residency).
- `window.__SBGAME_DIAGNOSTICS__.rendererResources()` -> live Babylon engine, scene, mesh, geometry, material, and texture counts.

## 4. Interactive In-Game MicroProfiler UI (`Ctrl+F6`)

| Shortcut / Button | Action |
| --- | --- |
| `Ctrl+F6` | Toggle `SBGame microprofiler` modal (`Timeline`, `Timers`, `Counters`, `Logs`) |
| `Ctrl+P` | Pause / resume coordinated capture across all 8 lanes |
| `2 s` / `5 s` / `10 s` / `30 s` | Clear buffers, record for exact duration, and auto-freeze |
| `Save HTML + Trace` | Off-thread Worker export of self-contained `.html` viewer + Chrome/Perfetto `.trace.json` |

## 5. Dedicated Server & Soak Verification

- **Dedicated server timed capture:**
  ```bash
  npm run server -- \
    --asset-pack assets/speedbusters-assets.zip \
    --profile-output /tmp/sbgame-server-profile \
    --profile-delay 5 \
    --profile-duration 10
  ```
- **Profiler UI & multi-lane smoke test:** `npm run smoke:profiler`
- **Fast virtual 30-minute ring-buffer & string-interning soak:**
  ```bash
  node --expose-gc --import tsx tools/performance/profiler-soak.ts --duration 1800 --virtual
  ```
- **Profiler overhead gates:**
  - Closed panel self-time p95 `<= 0.25 ms` per renderer/authority tick.
  - Live open panel (`profiler` + `profiler.ui`) p95 `<= 0.75 ms`.
  - Never allocate dynamic/per-tick span or counter names (`internedStringCount` must stabilize after warmup).
