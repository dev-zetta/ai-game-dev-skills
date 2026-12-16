---
name: opennox-microprofiler
description: >-
  Profile and diagnose OpenNox frame-time spikes, server ECS tick bottlenecks,
  asset-worker stalls, UDP networking bursts, and PixiJS/Babylon 3D render pass
  costs across coordinated runtime lanes using @zetta-app/microprofiler
  (Ctrl+F6 overlay, window.__OPENNOX_MICROPROFILER__, capture:profile, and
  analyze:profile). Use whenever investigating performance bottlenecks, frame
  stutters, high tick durations, or verifying before/after runtime optimizations.
license: MIT
---

# OpenNox Multi-Lane MicroProfiler Workflow

Use OpenNox's built-in multi-lane **MicroProfiler** (`@zetta-app/microprofiler`) whenever investigating frame-time spikes, server simulation tick bottlenecks, ECS system hotspots, asset worker decoding/compositing delays, UDP snapshot bursts, or validating before-and-after optimizations across `packages/{server,client,common}`.

Follow OpenNox's project-local temporary storage discipline (`node tools/with-project-tmp.mjs` / `python3 tools/run-extra-life-check.py` and `projectTmpFile()`) for every capture, export, and trace analysis command — never write traces, screenshots, or reports to system `/tmp`.

## Coordinated Runtime Lanes

OpenNox records lock-free circular typed-array ring buffers (`65,536` events per lane, lowest-RTT clock alignment, zero ring allocation while inactive) across all active runtime contexts:

| Lane (`context.id`) | Process / Thread | What It Measures |
| --- | --- | --- |
| `renderer` | `OpenNox Client / Renderer main` | `Frame interval` (`ms`), `Renderer frame`, `Entity visual sync`, `Body & VFX effects`, `Native walls & culling`, `Scene lighting`, `Native GUI draw`, `World raster & GPU submit`, `UDP message receive & decode`, `StateSync apply`, entity/FPS counters |
| `asset-worker-*` | `OpenNox Client / Asset worker` | Dedicated `MessagePort` lanes for `Decode PNG` (`upng-js`), `Composite spritesheet`, and `Composite frame layers` |
| `authority` | `OpenNox Server / Server authority` | `Tick wall time` (`ms`), `Authoritative simulation step`, `Scripts & pre-tick`, `Native frame simulation`, `Frame contacts`, `Post-collision & durations`, `Combat & event broadcast`, `Destroy queue & cleanup`, `World synchronization`, per-system `ecs.system` spans (`SystemRegistry.updateAll`), and active entity / UDP counters |
| `host` | `Electron Host / Electron host` | `Electron CPU` (`%`), `Electron RSS`, `Electron heap used`, and `Event loop delay p95` (`ms`) via `HostMicroProfiler` |

## Required Workflow

1. **Capture a Quiet Closed-Panel Baseline First**
   - Always record a baseline MicroProfiler trace on the exact map, renderer backend (`pixi` or `babylon`), and scenario **before** changing code.
   - Keep the interactive `Ctrl+F6` MicroProfiler overlay and F3 Debug dock **closed** during automated or benchmark measurement windows so `profiler.ui` / `250 ms` live snapshot polling does not perturb frame cadence.
   - Run MicroProfiler captures and V8 CPU sampling (`--cpu-profile` / CDP `Profiler.start`) in separate invocations (or start/stop V8 sampling strictly outside the measured frame/tick window).

2. **Attribute Bottlenecks from Leaves Upward (Per Lane)**
   - Inspect `worstFrames`, `dominantTimers` (comparing `inclusiveMs`, `exclusiveMs`, `p95Ms`, and `maximumMs`), and `counterPeaks` via `npm run analyze:profile -- <capture.trace.json>` (`--json` for structured output).
   - Renderer and Server authority run in separate OS processes (`SoloServerHost`, `HostedServerHost`, or standalone `packages/server`): **never sum** `Renderer frame` and `Authoritative simulation step` durations to infer frame or tick latency.
   - Attribute hotspots from the **leaves upward**: a parent span (`Authoritative simulation step` or `Renderer frame`) bounds its children; the largest **exclusive** leaf (`ecs.system/*`, `Scene lighting`, `Entity visual sync`, `World raster & GPU submit`, or between-frame `UDP message receive & decode`) is the real bottleneck.

3. **Instrument Hot Paths Without Dynamic String Churn**
   - Wrap new subsystems with `rendererLane.begin(category, name)` / `try { ... } finally { rendererLane.end(span); }` on the client or `authorityLane.begin(category, name)` / `authorityLane.end(span)` on the server.
   - Always pass **static string literals** (or constructor names cached once at registration) for `category` and `name` so `@zetta-app/microprofiler`'s 1,024-entry string table stays bounded and inactive/closed-panel overhead remains well below `0.25 ms` p95.

4. **Verify Before vs. After & Visual/Behavioral Parity**
   - Re-run the identical capture command after applying an optimization and report before/after `p95Ms`, `maximumMs`, `exclusiveMs`, and `calls` for the targeted spans alongside frame/tick wall-clock metrics.
   - Pair renderer hot-path optimizations with zero-tolerance GPU pixel checks (`opennox-renderer-diagnostics`) and server ECS optimizations with unit/campaign smoke verification (`opennox-smoke-verify`).

Read [MicroProfiler runbook](references/microprofiler-runbook.md) for CLI capture commands, standalone server `--profile-output` flags, `window.__OPENNOX_MICROPROFILER__` APIs, interactive `Ctrl+F6` shortcuts, and `analyze:profile` usage.
