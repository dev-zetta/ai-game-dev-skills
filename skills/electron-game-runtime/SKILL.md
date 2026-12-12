---
name: electron-game-runtime
description: Architect, tune, and debug Electron desktop game runtimes across Linux, Windows, and macOS. Use for main/preload/renderer process boundaries, IPC and MessagePort throughput, Chromium GPU/Wayland/X11/Vulkan startup switches, V8 heap and memory hygiene, deterministic smoke or soak harnesses, and desktop startup or packaging optimization.
license: MIT
---

# Electron game runtime

Use this skill when building, optimizing, or debugging an Electron-hosted game or real-time graphics app (for example Babylon.js, PixiJS, Three.js, or custom WebGPU/WebGL2 engines). Keep the renderer focused on smooth frame pacing, keep main-process I/O asynchronous, and treat Chromium GPU flags as explicit, verifiable contracts.

## When to use

- Designing or auditing Electron `main` / `preload` / `renderer` boundaries, IPC protocols, or worker ownership.
- Diagnosing Linux Wayland/X11, Windows D3D12/DXGI, or macOS Metal GPU initialization, WebGPU/Vulkan switches, vsync pacing, or HiDPI scaling mismatches.
- Eliminating IPC bottlenecks, main-process stalls, renderer memory leaks, or slow cold startup.
- Building deterministic automated launch, smoke, playtest, or benchmark runners for Electron apps.

**Not this skill:** GPU shader/draw-call/buffer tuning (`webgpu-webgl-vulkan-optimization`), V8 hot-loop or TypedArray data-structure optimization (`typescript-realtime-performance`), or engine-specific PixiJS/SBGame qualification (`pixijs-performance`, `sbgame-renderer-profiling`).

## Core rules

### 1. Keep process boundaries clean and secure

- Default `BrowserWindow` `webPreferences` to `contextIsolation: true`, `nodeIntegration: false`, and `sandbox: true` (disable `sandbox` only when a verified preload dependency requires Node APIs, and document why).
- Expose a narrow, typed API via `contextBridge.exposeInMainWorld(...)`. Never expose raw `ipcRenderer`, `fs`, or arbitrary shell execution to the renderer.
- Never block the Electron main process with synchronous filesystem (`fs.*Sync`), archive decompression, or heavy JSON serialization while a game loop is active; offload heavy host work to Node `worker_threads` or async streams.

### 2. Avoid chatty per-frame IPC

- Do not call `ipcRenderer.invoke` or `ipcRenderer.send` per entity or per frame in a 60–144 Hz loop. Structured cloning across the Chromium IPC boundary adds latency spikes and main-process wakeups.
- Batch telemetry, diagnostics, and state snapshots on a low cadence (e.g., 5–20 Hz or on discrete state transitions).
- For high-frequency binary streams (audio, asset chunks, local authority snapshots, replay frames), transfer `ArrayBuffer` / `Uint8Array` payloads over `MessageChannelMain` / `MessagePort` or keep simulation inside dedicated renderer Web Workers so the main process is not on the frame critical path.

### 3. Control Chromium startup switches and environment explicitly

- Always clear inherited `ELECTRON_RUN_AS_NODE` in launcher scripts (`delete env.ELECTRON_RUN_AS_NODE`); IDE terminals and Electron-based editors frequently export it, causing Electron to launch as plain Node instead of a GUI runtime.
- Pass Chromium command-line switches **before** the app entry script or via `app.commandLine.appendSwitch(...)` **before** `app.whenReady()`.
- Record the actually observed GPU backend and adapter (`app.getGPUFeatureStatus()`, `app.getGPUInfo('basic')`, and WebGPU `adapter.info` or WebGL `WEBGL_debug_renderer_info`) on startup so a silent fallback to SwiftShader or llvmpipe is caught immediately.
- Never extrapolate performance from a software rasterizer or a background-throttled window. For automated soak or benchmark runs, disable background throttling (`backgroundThrottling: false`, `--disable-renderer-backgrounding`, `--disable-background-timer-throttling`) and isolate `userData` / scratch directories so caches do not cross-contaminate runs.

### 4. Manage memory, lifecycle, and startup time

- Bound Node/V8 memory explicitly in CLI tools, converters, and soak runners (`--max-old-space-size`, `--max-semi-space-size`), and track renderer memory over long sessions with `process.getProcessMemoryInfo()` and `performance.memory` (when enabled).
- Explicitly close `ImageBitmap`, release GPU textures/buffers, terminate unused workers, and remove IPC listeners on scene teardown or window close to prevent cross-match leaks.
- Keep cold startup fast: lazy-load heavy UI routes, devtools panels, and audio/asset decoders after first interactive paint; avoid unpacking thousands of loose files when an ASAR or indexed binary pack can be memory-mapped or streamed.

## Diagnostic workflow

1. **Verify the launch environment**: confirm `ELECTRON_RUN_AS_NODE` is unset, inspect exact Chromium flags, display server (`WAYLAND_DISPLAY` vs `DISPLAY`), and `devicePixelRatio`.
2. **Verify the GPU path**: inspect `app.getGPUFeatureStatus()` and the renderer's active backend/adapter to confirm hardware acceleration (no SwiftShader/llvmpipe fallback).
3. **Separate host stalls from renderer stalls**: check whether frame spikes correlate with main-process IPC handlers, disk I/O, or renderer/GPU work.
4. **Profile with clean isolation**: use a dedicated `--user-data-dir` and local scratch directory, keep DevTools closed during quiet timing windows, and compare before/after with identical window size, scale factor, and GPU switches.

## References

- Read [references/electron-switches-and-ipc.md](references/electron-switches-and-ipc.md) for the platform GPU/Ozone switch matrix, IPC and `MessagePort` budgets, automated launch harness checklist, and diagnostic commands.
