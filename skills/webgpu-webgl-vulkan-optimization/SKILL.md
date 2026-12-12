---
name: webgpu-webgl-vulkan-optimization
description: Diagnose and optimize WebGPU, WebGL2, and Vulkan (Dawn and ANGLE) rendering performance in browser and Electron games. Use for draw-call and bind-group reduction, WGSL/GLSL pipeline compilation hitches, dynamic vertex/index buffer updates, shadow and render-target pass budgeting, instancing, GPU vs CPU attribution, and Linux/Windows/macOS Vulkan or ANGLE backend issues.
license: MIT
---

# WebGPU, WebGL2, and Vulkan optimization

Use this skill for engine-agnostic GPU and graphics-API optimization across WebGPU (Dawn on Vulkan, D3D12, or Metal) and WebGL2 (ANGLE on Vulkan, D3D11, OpenGL, or Metal), whether driving raw APIs, Babylon.js, PixiJS v8, or Three.js.

## When to use

- Frame rate is limited by draw-call submission, bind-group/state churn, shader compilation hitches, overdraw, or render-target passes.
- Dynamic geometry (mesh deformation, tilemaps, particles, UI meshes) causes spikes during updates or impacts.
- Performance or visual parity diverges between WebGPU and WebGL2, or between Linux Vulkan/Wayland and other platforms.

**Not this skill:** general cross-engine profiling workflow (`performance-optimization`), Electron launch/IPC/process architecture (`electron-game-runtime`), or V8/TypeScript CPU data-structure tuning (`typescript-realtime-performance`).

## Core workflow

1. **Verify the real backend and adapter first.** Confirm whether the runtime is actually on WebGPU or WebGL2 and on hardware Vulkan/D3D12/Metal rather than SwiftShader or llvmpipe. Never optimize against a software fallback.
2. **Split CPU submission from GPU execution.**
   - High JS time in `render()`, `draw()`, `submit()`, or command encoding means **CPU submission bound** (draw-call count, bind-group creation, uniform packing, scene-graph traversal, culling).
   - High GPU pass time with low JS time means **GPU bound** (fill-rate/overdraw, fragment shader ALU/bandwidth, shadow-map resolution, MSAA resolves, or large render-target chains).
   - High wall-clock interval with low CPU and low GPU time points to **presentation/swapchain stalls**, compositor vsync mismatches, or synchronous GPU readbacks (`readPixels`, `mapAsync` stalls).
3. **Attack the largest pass or submission multiplier first**, then re-measure on **both** WebGPU and WebGL2 whenever shared rendering code changes.

## High-impact optimization patterns

### 1. Cut draw calls, pipeline switches, and bind-group churn

- **Batch and instance:** merge static environment geometry by material/atlas; use GPU instancing (`drawIndexed` with `instanceCount`, `InstancedMesh` / thin instances, or instanced sprite buffers) for repeated props, wheels, foliage, or tiles.
- **Reuse WebGPU bind groups and layouts:** do not create new `GPUBindGroup` objects per frame or per draw. Pack per-object transforms/params into a shared uniform or storage buffer and index via dynamic offsets or `instance_index`.
- **Use `GPURenderBundle` for static/semi-static passes:** record static world draw calls once into a render bundle and replay via `executeBundles` to collapse JS command-encoding overhead.
- **Avoid WebGL2 state thrashing:** keep VAOs bound per mesh, pack textures into atlases or texture arrays (`TEXTURE_2D_ARRAY`), sort transparent/opaque passes to minimize `useProgram` and texture-unit churn, and avoid redundant `getUniformLocation` / `getError` / `getParameter` queries on the hot path.

### 2. Update dynamic buffers in place (zero mid-frame mesh rebuilds)

- Never destroy and rebuild GPU meshes, vertex buffers, or index buffers during gameplay events (collisions, deformation, chunk reveals, sprite batch changes).
- Pre-allocate updatable vertex/index buffers once at load (`BufferUsage.COPY_DST | VERTEX` in WebGPU; `DYNAMIC_DRAW` in WebGL2).
- Coalesce multiple simulation mutations within a tick and flush to the GPU **at most once per frame** using dirty flags, dirty sub-ranges, or 3D/2D AABB + bitmask culling (`queue.writeBuffer` / `bufferSubData` only for touched ranges).
- Never call synchronous GPU readbacks (`gl.readPixels`, `gl.finish`, `buffer.mapAsync` awaited on the render tick) during gameplay.

### 3. Eliminate shader and pipeline compilation hitches

- Warm WGSL/GLSL shaders and `GPURenderPipeline` / `WebGLProgram` variants during loading or transition screens with `createRenderPipelineAsync` (WebGPU) or `KHR_parallel_shader_compile` (WebGL2).
- Avoid mutating shader `#define` sets, cloning materials, or introducing new blend/depth/MSAA pipeline permutations mid-match.
- Keep bind-group layouts and vertex-buffer layouts canonical so pipelines can be shared across meshes.

### 4. Budget render targets, shadows, and overdraw

- Audit every offscreen render target (shadow maps, minimaps, mirrors, reflections, post-process bloom/blur): each RTT multiplies scene traversal, culling, and draw submission.
- Throttle or dirty-gate secondary RTTs (e.g., render minimaps or static shadow maps on demand or at reduced cadence, restrict shadow casters to the active frustum/radius, and disable unused post-process passes).
- Reduce pixel overdraw: render opaque geometry front-to-back with depth writes enabled, minimize full-screen alpha-blended layers, and watch `devicePixelRatio` (2x DPR = 4x fragment work).

### 5. Watch Vulkan, Dawn, and ANGLE backend specifics

- **Linux Vulkan (Mesa RADV/ANV, NVIDIA):** check for non-conformant driver warnings, swapchain resize stalls on Wayland/X11, and dynamic uniform buffer limit caps (`maxDynamicUniformBuffersPerPipelineLayout` — Dawn/Vulkan may clamp layouts if exceeded).
- **WebGPU vs WebGL2 parity:** validate coordinate handedness, depth range (`[0, 1]` in WebGPU vs `[-1, 1]` in WebGL2 clip space), sRGB/linear render-target formats, and alpha premultiplication on both backends after any shader or RTT change.

## References

- Read [references/gpu-backend-checklist.md](references/gpu-backend-checklist.md) for GPU timing queries, CPU-vs-GPU triage signatures, Dawn/ANGLE/Vulkan gotchas, and buffer-upload patterns.
