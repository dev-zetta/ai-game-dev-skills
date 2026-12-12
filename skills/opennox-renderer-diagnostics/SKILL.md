---
name: opennox-renderer-diagnostics
description: >-
  Profile, benchmark, and visually verify OpenNox PixiJS and Babylon 3D
  rendering, GPU smoke matrices, pixel-identical VFX optimizations, frame
  cadence, and movie/audio playback settings. Use when diagnosing low FPS or
  ~1 FPS cadence, optimizing Babylon spells/lighting, running the 19-suite GPU
  matrix, or changing client movie/audio presentation.
license: MIT
---

# OpenNox Dual-Renderer GPU & Cadence Diagnostics

Locate the OpenNox checkout containing `packages/client/src/backends/{pixi,babylon}/`, `tools/run-m4-gpu-matrix.py`, `tools/babylon-effects-gpu-smoke.ts`, `docs/BABYLON_EFFECTS_PERFORMANCE.md`, and `docs/native-ui-cadence.md`. Note that `useRendererBootstrap.ts` defaults `backend = 'pixi'` even on the `babylon_3D` branch; always confirm which backend is active before attributing visual or performance behavior.

- **Verify the active GPU/WebGL stack before suspecting drivers:** confirm Electron's active WebGL renderer string (for example `ANGLE (Intel/AMD, Mesa ...)`) on Wayland and X11 before recommending any host package changes. Never infer software rendering merely because `vulkaninfo` lists `llvmpipe` alongside hardware ICDs, and never mutate host packages without explicit approval.
- **Preserve pixel-identical visuals when optimizing Babylon hot paths:** freeze pre-change reference captures, keep effect counts/formulas/draw order intact, complete manual particle emission and await shader readiness prior to both reference and candidate screenshots, and require zero-tolerance (`maxDiff = 0`, `overOne = 0`) pixel comparisons via `tools/babylon-effects-gpu-smoke.ts` without relaxing thresholds.
- **Account for display-server ceilings & WebGL context recovery:** compare matched scenes separately on native Wayland vs isolated Xwayland (`tools/run-m4-gpu-matrix.py`), since Xwayland can impose an external ~34 FPS presentation ceiling unrelated to Babylon effect code.
- **Probe intermittent ~1 FPS cadence and movie/audio ownership non-invasively:** sample existing public diagnostics (`fps`, `frameLimit`, `drawn`, `backgroundThrottling`, `idleSeconds`) from a main-process timer without injecting renderer `requestAnimationFrame` callbacks or pixel reads, verify hidden Main menu music stays silent during startup/ending movies, and keep diagnostic runs that fail campaign handshakes strictly separate from movie/audio acceptance.

Read [GPU matrix and cadence](references/gpu-matrix-and-cadence.md) for Babylon hot-path invariants (`magicPoints.ts`, `emissiveLayer.ts`, `nativeDrawableLight.ts`), the 19-suite GPU matrix runner, cadence probe rules, and the `client-settings.json` `playVideos` development toggle.
