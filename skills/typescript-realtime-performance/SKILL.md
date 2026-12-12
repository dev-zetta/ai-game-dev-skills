---
name: typescript-realtime-performance
description: Write and optimize real-time TypeScript and V8 hot paths for games and interactive apps. Use for zero-allocation frame loops, TypedArray and SoA data layouts, V8 hidden-class and GC pause elimination, Web Worker Transferable and SharedArrayBuffer protocols, HUD/DOM update throttling, and low-overhead microprofiling.
license: MIT
---

# TypeScript real-time performance

Use this skill when writing or optimizing TypeScript code that runs on a real-time frame or simulation budget (60–144 Hz game loops, physics, collision, AI, pathfinding, entity systems, asset decoding, multi-worker pipelines, and live HUD bridges in browsers or Electron).

## When to use

- Eliminating V8 GC hitches, allocation churn, or CPU hotspots in simulation, physics, AI, or renderer-prep code.
- Designing high-throughput data structures (`TypedArray` / SoA), object pools, or multi-worker message protocols.
- Stopping HUD/UI framework re-renders (React, Ember/Glimmer, DOM) from stealing frame budget from the canvas.
- Adding low-overhead profiling spans or diagnosing V8 CPU profiles.

**Not this skill:** GPU draw calls, shaders, or Vulkan/WebGPU/WebGL2 pipelines (`webgpu-webgl-vulkan-optimization`), Electron process/IPC/Chromium flags (`electron-game-runtime`), or general cross-engine triage (`performance-optimization`).

## Core rules

### 1. Zero-allocation steady-state hot loops

- Treat per-frame heap allocations in `tick()`, `step()`, `update()`, and `render()` as bugs: short-lived objects, arrays, closures, `.map()`/`.filter()` chains, spread clones (`{ ...a }`, `[...arr]`), and template strings trigger V8 Scavenger (minor GC) and eventually Mark-Compact (major GC) pauses.
- Reuse module- or system-owned scratch objects (vectors, matrices, AABBs, raycast hit structs) and preallocated `TypedArray` buffers.
- Use indexed `for (let i = 0; i < n; i++)` loops in hot paths rather than allocating iterators or closures.
- Pool transient entities, particles, events, and message envelopes; reset fields in place on release instead of allocating fresh instances.

### 2. Prefer TypedArrays, flat indices, and SoA layouts

- Store dense numeric state (positions, velocities, vertex data, spatial-grid cells, tile flags, damage weights) in `Float32Array`, `Int32Array`, `Uint32Array`, or `Uint16Array` rather than arrays of small JS objects.
- Use Structure-of-Arrays (SoA) or interleaved flat buffers so tight loops iterate contiguously with zero pointer chasing and zero boxed heap numbers.
- Use 32-bit bitmasks (`Uint32Array` / integer bitfields) and integer entity IDs for O(1) dirty-flag checks, layer masks, and broadphase culling instead of `Set<string>` or `Map<string, ...>` lookups inside inner loops.

### 3. Keep V8 hidden classes (Maps) and arrays monomorphic

- Initialize every property of a hot-path object in the constructor in the exact same order and with consistent initial types (`0` for numbers, `null` for optional object refs — avoid mixing `undefined` and numbers or adding properties dynamically later).
- Never use `delete obj.prop` on hot objects (it transitions objects to slow dictionary mode); set a sentinel value or track active count with a dense swap-remove array.
- Keep numeric JS arrays packed and homogeneous (`PACKED_SMI_ELEMENTS` or `PACKED_DOUBLE_ELEMENTS`): avoid sparse holes (`new Array(n)` left uninitialized) and avoid mixing numbers with objects/strings in the same array.
- Avoid megamorphic dispatch (calling a method on 5+ distinct object shapes at the same call site inside an inner loop); group work by component/archetype or branch on a compact numeric tag.

### 4. Offload heavy work to Workers with zero-copy transfers

- Keep the renderer main thread dedicated to input sampling, snapshot interpolation, HUD updates, and GPU command submission.
- Move simulation, physics, pathfinding, asset decompression, and network decoding to dedicated Web Workers (or Node `worker_threads` for host authority).
- Avoid structured-cloning large object graphs every tick. Serialize hot snapshots into reusable `ArrayBuffer` / `TypedArray` views and pass them via `postMessage(buf, [buf])` (ping-pong transfer ownership) or `SharedArrayBuffer` + `Atomics` when COOP/COEP or Electron allows it.
- Batch worker messages to once per simulation tick or frame.

### 5. Protect the frame loop from HUD and DOM churn

- Decouple live HUD updates from the 60–144 Hz render loop: quantize/dirty-check values (e.g., integer speed/HP, formatted timer at 10–20 Hz) and push state to React/Ember/DOM only when displayed values actually change.
- Never interleave DOM layout reads (`getBoundingClientRect`, `offsetWidth`) with style writes inside a frame; use fixed-width containers and `font-variant-numeric: tabular-nums` so changing timers or counters do not trigger layout reflows.

### 6. Instrument with low-overhead profiling and clean TypeScript builds

- Use static string literals for microprofiler span names (no template strings or per-frame string concatenation) and guard disabled paths with a single boolean check so closed-panel instrumentation stays well under `0.25 ms` p95.
- Use `import type` for type-only imports, prefer union literals or numeric `const` maps over runtime reflection/decorators in hot modules, and split heavy non-gameplay tools (editors, debug panels, converters) into lazy Vite/Rolldown chunks so cold startup stays fast.

## References

- Read [references/v8-and-worker-patterns.md](references/v8-and-worker-patterns.md) for concrete before/after TypeScript hot-path patterns, SoA buffers, Transferable ping-pong rings, dirty-checked HUD bridges, and V8 CPU/GC profiling steps.
