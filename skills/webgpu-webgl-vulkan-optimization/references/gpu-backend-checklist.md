# WebGPU, WebGL2, and Vulkan backend checklist

## CPU vs GPU attribution tools

| Target | CPU submission / JS | GPU execution / passes |
|---|---|---|
| WebGPU (Dawn) | V8 CPU profile, in-app microprofiler around `beginRenderPass` / `draw*` / `submit` | `timestamp-query` feature (`writeTimestamp` / `timestampWrites` on render/compute passes, resolved asynchronously with a ring of readback buffers) |
| WebGL2 (ANGLE) | V8 CPU profile, Spector.js command count & redundant state audit | `EXT_disjoint_timer_query_webgl2` (polled asynchronously a few frames later, never blocking) |
| Native Vulkan / D3D12 / Metal (Electron) | Electron/Chromium tracing (`--trace-startup`, Perfetto/DevTools Performance) | RenderDoc frame capture (Vulkan/D3D12/GL), GPU vendor profilers (RGP for AMD/RADV, Nsight for NVIDIA, Metal System Trace) |

## Symptom-to-cause triage

| Symptom | Likely bottleneck | First fix to test |
|---|---|---|
| High JS time in `render()` / command encoding, low GPU utilization | Draw-call / bind-group / scene-traversal overhead | Merge static meshes, instance repeated geometry, reuse bind groups, use `GPURenderBundle` |
| One-time 50–400 ms hitch on first effect, enemy, or camera view | Pipeline / shader compilation (`createRenderPipeline` / `linkProgram`) | Pre-warm pipeline variants asynchronously during load; cut `#define` permutations |
| Periodic spike on collision, tile reveal, or animation event | Mid-frame mesh rebuild or full-buffer reallocation/upload | Pre-allocate updatable buffers, dirty-gate uploads, flush once per frame |
| Steady low FPS that improves linearly when halving canvas resolution | Fill-rate / fragment shader / overdraw / MSAA bound | Cap render scale / DPR, cut transparent overdraw, simplify fragment math or RTT chain |
| High frame interval (`p95`/`p99`) with low JS and low GPU time | Present/swapchain stall, synchronous readback, or compositor vsync mismatch | Remove `readPixels`/`finish`/`mapAsync` stalls; verify Ozone Wayland/X11 present mode |

## Buffer upload & uniform packing rules

1. **Coalesce uniform writes:** pack per-frame camera/light/time uniforms into one `Float32Array` and submit a single `queue.writeBuffer` (WebGPU) or UBO `gl.bufferSubData` (WebGL2) per pass.
2. **Respect alignment:** WebGPU uniform buffers require 256-byte alignment for dynamic offsets (`minUniformBufferOffsetAlignment`); `writeBuffer` sizes and offsets must be multiples of 4 bytes.
3. **Avoid staging-buffer stalls:** never call `mapAsync` on a buffer still referenced by in-flight commands; rotate a 2–3 slot ring buffer for async readbacks (timestamps, picking, stats).
4. **Skip untouched sub-meshes:** track per-submesh dirty flags or bounding boxes so localized updates (e.g., vehicle chassis denting or dirty map chunks) only re-upload affected vertex ranges.

## Dawn / ANGLE / Vulkan gotchas

- **Dynamic buffer limits:** WebGPU defaults `maxDynamicUniformBuffersPerPipelineLayout` to 8 (and Dawn/Vulkan may clamp or warn when shaders request more); prefer storage buffers or packed UBOs over many separate dynamic uniform bindings.
- **Depth & UV conventions:** WebGPU NDC depth is `[0, 1]` and texture `(0, 0)` is top-left; WebGL2 NDC depth is `[-1, 1]` and `gl.texImage2D` defaults to bottom-left unless `UNPACK_FLIP_Y_WEBGL` is set. Always verify shadow-map bias, RTT sampling, and post-process UVs on both backends.
- **Silent software fallback:** always log the adapter vendor/architecture and fail benchmark runs if `SwiftShader`, `llvmpipe`, or `Software Adapter` is selected.
- **Validation overhead:** disable WebGL `gl.getError()` checks and verbose GPU validation layers during performance measurements; keep them enabled in debug/test runs.
