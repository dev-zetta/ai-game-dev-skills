---
name: heavenbench-verify
description: Build and verify HeavenBench (uniginex) host/contract CTests, Filament material packages, sequential Vulkan and OpenGL native GPU smoke suites, procedural and real-asset render test scenes, and full Heaven benchmark profiles. Use after C++, shader/material, asset-loader, or vendored Filament changes.
license: MIT
---

# HeavenBench renderer and visual audit verification

Locate the `uniginex` checkout containing `benchmark/`, `scripts/build.sh`, `scripts/visual_audit.py`, and `tests/visual/`. Verify code fixes, shader/material edits, and Filament upgrades against the real GPU renderer, feature test scenes, and full Heaven scene — never stop at compilation or CPU tests alone.

- **Keep GPU workloads strictly serial:** never run two GPU processes concurrently on the same device. Check free disk space (`df -h .`) before large visual audits, and never delete `build/` wholesale (it holds retained audit evidence alongside build trees).
- **Build and run host/contract CTests first:** regenerate `.filamat` and `rhi/materials_data.{h,cpp}` first when `.mat`, `.glsl`, or `matc` changed (`./scripts/build.sh --materials` or `--materials-all`), then build `build/renderer` and `build/tools` and pass all non-smoke CTests using an executable `TMPDIR` outside `/tmp` and outside the repo root.
- **Run native GPU smoke suites on both backends:** execute `heaven_benchmark_smoke` sequentially on Vulkan and on the forced OpenGL fallback, checking X11 (`SDL_VIDEODRIVER=x11`) as well when Wayland fractional scaling affects drawable resize checks.
- **Capture and QA feature render test scenes + full Heaven tour:** run `scripts/visual_audit.py` and `scripts/render_test_scene_audit.py` on `real_asset_test_scenes.json` (18 cases) and `render_test_scenes.json` (87 cases — filtered with `--case` + `--partial` only for narrow fixes, full manifests for refactors/Filament rebases), followed by a full-scene Heaven profile or capture run via `./scripts/run.sh`.

Read [commands and visual audit](references/commands-and-visual-audit.md) for exact CLI invocations, Wayland fractional-scaling notes, and the required 5-point verification summary (host CTest counts, Vulkan/OpenGL smoke counts, visual QA counts, benchmark FPS/score/fallback counters, and residual limits).
