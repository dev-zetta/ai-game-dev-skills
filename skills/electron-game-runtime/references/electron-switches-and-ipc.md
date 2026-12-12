# Electron GPU switches, IPC budgets, and launch harnesses

## Startup switch matrix

Apply Chromium switches before `app.whenReady()` (or on the Electron CLI before the app entry file). Always verify switches against the project's pinned Electron/Chromium major version because experimental feature names evolve.

| Goal | Switches / Settings | Notes |
|---|---|---|
| Linux Wayland / X11 selection | `--ozone-platform-hint=auto`, `--ozone-platform=wayland`, or `--ozone-platform=x11` | Pin `x11` or `wayland` explicitly when capturing deterministic screenshots or benchmarking compositor pacing. |
| Deterministic 1:1 capture scale | `--force-device-scale-factor=1` | Prevents fractional HiDPI scaling from changing backbuffer pixel count between hosts or test runs. |
| WebGPU / Vulkan on Linux | `--enable-unsafe-webgpu`, `--enable-features=Vulkan,VulkanFromANGLE,DefaultANGLEVulkan` | Test on target Mesa/RADV/ANV or NVIDIA drivers; verify the renderer actually selects hardware Vulkan/Dawn instead of SwiftShader. |
| Uncapped frame-time measurement | `--disable-gpu-vsync`, `--disable-frame-rate-limit` | Use only during uncapped headroom benchmarks; keep normal vsync/present pacing for release qualification. |
| Prevent background throttling | `webPreferences: { backgroundThrottling: false }`, `--disable-renderer-backgrounding`, `--disable-background-timer-throttling`, `--disable-backgrounding-occluded-windows` | Required for automated soak tests and multi-client local multiplayer runners where windows may lose focus. |
| Isolated test profile | `--user-data-dir=/path/to/scratch/profile` | Prevents shader caches, localStorage, and settings from leaking across benchmark or smoke runs. |

## Environment hygiene in launchers

1. **Strip `ELECTRON_RUN_AS_NODE`**:
   ```ts
   const env = { ...process.env };
   delete env.ELECTRON_RUN_AS_NODE;
   ```
2. **Route temporary files to a bounded scratch root**: set `TMPDIR`, `TMP`, and `TEMP` to a run-owned directory and clean it up after archiving logs and reports.
3. **Propagate termination signals**: forward `SIGINT` and `SIGTERM` from wrapper scripts to the Electron child process so orphaned GPU/renderer processes do not linger and hold locks or VRAM.

## IPC and worker communication budgets

| Pattern | Good for | Avoid for |
|---|---|---|
| `ipcRenderer.invoke` / `ipcMain.handle` | Settings load/save, file dialogs, match setup, asset pack queries (< 20 calls/sec) | Per-frame simulation ticks, per-entity updates, high-rate input polling |
| `ipcRenderer.send` (batched) | 5–20 Hz diagnostics/telemetry snapshots, discrete UI events | Unbatched per-object logs or per-frame JSON dumps |
| `MessageChannelMain` / `MessagePort` + `Transferable` | Binary streaming between main/utility process and renderer without main-thread JSON churn | Small one-off request/response RPCs |
| Renderer `Worker` + `Transferable` / `SharedArrayBuffer` | Simulation, physics, AI, pathfinding, asset decoding, network protocol | Anything requiring direct OS filesystem or native OS dialogs |

## Runtime diagnostics checklist

- **GPU feature status**: call `app.getGPUFeatureStatus()` in main and log `webgpu`, `webgl2`, `vulkan`, and `gpu_compositing`.
- **Adapter identity**: verify hardware vendor/device IDs and renderer strings; fail fast in benchmarks if `SwiftShader`, `llvmpipe`, or `Basic Render Driver` is reported.
- **Process memory**: sample `process.getProcessMemoryInfo()` and `app.getAppMetrics()` at startup, mid-session, and post-teardown to catch renderer, GPU, or utility-process leaks.
- **Startup tracing**: use `--trace-startup=*,disabled-by-default-toplevel.flow --trace-startup-file=...` or V8 `--cpu-prof` to attribute cold-boot time between main-process module loading, preload, Vite bundle evaluation, and GPU context creation.

## Automated smoke and soak harness contract

- Emit a single machine-readable result line or JSON report on exit (covering `ok`, `mode`, `backend`, `adapter`, `errors`, `failedRequests`, and `exitCode`).
- Listen for `render-process-gone`, `child-process-gone`, `did-fail-load`, `console-message` (error level), and `pageerror` so silent crashes or unhandled rejections fail the run immediately.
- Enforce a hard watchdog timeout so a hung GPU context or modal dialog cannot stall CI or local automation.
