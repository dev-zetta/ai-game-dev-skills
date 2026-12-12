---
name: sbgame-microprofiler
description: Profile and diagnose SBGame frame-time spikes, stutters, freezes, collision/physics slowdowns, worker stalls, and UI/HUD redraw costs across all 8 coordinated runtime lanes using the built-in SBGame MicroProfiler (@sbgame/profiler, Ctrl+F6, window.__SBGAME_DIAGNOSTICS__, capture:profile, and analyze:profile). Use proactively whenever investigating lags/freezes or before and after implementing performance-sensitive rendering, physics, deformation, AI, audio, network, or HUD changes.
license: MIT
---

# SBGame MicroProfiler Workflow

Use SBGame's built-in multi-lane **MicroProfiler** (`@sbgame/profiler`) whenever investigating frame-time spikes, stutters, freezes, input/network lag, or validating runtime optimizations across rendering, physics/collisions, mesh deformation, AI, audio, prediction, or HUD updates.

Unlike the 180-second sustained GPU qualification cell (`sbgame-renderer-profiling`), the **SBGame MicroProfiler** captures exact microsecond spans, counters, flows, and structured logs simultaneously across all **8 coordinated runtime lanes** (`Renderer main`, `Asset worker`, `Network worker`, `Prediction worker`, `Simulation-prediction worker`, `Ambience worker`, `Local authority worker`, and `Electron host`) in 2–15 seconds.

## Required Workflow

1. **Capture a Quiet Baseline Before Editing Code**
   - Always record a baseline MicroProfiler capture on the exact workload that exhibits the symptom (e.g., `--scenario collision` or `--scenario cruise`) **before** changing code.
   - Keep diagnostic UI overlays (`Developer tools` dock and `Ctrl+F6` MicroProfiler modal) **closed during the active measurement window** so `profiler.ui` / `profiler.coordination` (`Coordinated snapshot`) does not add polling work to the measured frames.
   - When combining V8 CPU sampling (`--cpu-profile` / CDP `Profiler.start`), start V8 sampling **before** starting wall-clock `requestAnimationFrame` timing and stop `requestAnimationFrame` timing **before** calling `Profiler.stop` or `profilerSnapshot()`, because V8 profiler trampoline installation and snapshot coordination pause the isolate for 300–400 ms.
   - Run the checked-in capture CLI from the `SBGame` root (`npm run capture:profile`) to handle all of these boundaries automatically.

2. **Attribute Spikes Across All 8 Lanes (Leaves Upward)**
   - Inspect both **wall-clock frame intervals** (`p50`, `p95`, `p99`, `maxMs`, `spikesOver18Ms`) and **MicroProfiler spans** (`worstFrames`, `dominantTimers` sorted by `maximumMs` and `exclusiveMs`).
   - Interpret spikes from the **leaves upward**: a long parent (`Renderer frame` or `Snapshot and scene presentation`) only bounds its children; the largest **exclusive** child or between-frame worker callback (`network.onmessage`, `spawnCollisionEffect`, `Deform car mesh buffers`, `prediction :: replay-seed`, `authority :: Authoritative simulation step`) is the actionable bottleneck.
   - If a freeze appears in wall-clock `requestAnimationFrame` intervals (`dt > 25 ms`) without a matching `Renderer frame` duration, check work running **between** `runRenderLoop` ticks (e.g. `onmessage` batches, mid-race GPU buffer/pipeline creation, or synchronous asset/DOM work) and add targeted `rendererProfiler.begin(category, name)` / `rendererProfiler.end(token)` spans around candidate callbacks.

3. **Instrument New Hot Paths Cleanly**
   - When adding or optimizing non-trivial runtime subsystems, wrap distinct phases with `rendererProfiler.begin(category, name)` / `try { ... } finally { rendererProfiler.end(token); }` (or the lane's local `createProfiler` instance).
   - Use static string names (never dynamic per-frame interpolated span names) so `@sbgame/profiler`'s string table stays bounded and closed-panel profiler overhead stays below the `0.25 ms` p95 budget.

4. **Verify Before vs. After on the Identical Workload**
   - Re-run `npm run capture:profile` with the exact same `--scenario` and `--backend` after applying the fix.
   - Report a before-vs-after comparison table citing `maxMs` and `totalMs` of the targeted MicroProfiler spans, `Renderer frame` max/mean, wall-clock `p95`/`p99`/`maxMs`, zero console/WebGPU errors, and clean profiler overhead (`< 0.25 ms` closed-panel p95).
   - Clean any disposable `/tmp` trace or profile files once key metrics and required screenshots are archived.

Read [MicroProfiler runbook](references/microprofiler-runbook.md) for CLI invocations, the 8-lane architecture, `window.__SBGAME_DIAGNOSTICS__` bridge APIs, interactive `Ctrl+F6` controls, dedicated server `--profile-output` captures, and `analyze:profile` commands.
