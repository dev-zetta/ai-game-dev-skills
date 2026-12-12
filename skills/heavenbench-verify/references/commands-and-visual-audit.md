# Commands and visual audit

Run all commands sequentially from the `uniginex` checkout root on a host with an attached desktop display (`XDG_RUNTIME_DIR` / `DISPLAY`) and `/dev/dri/*` access.

## 1. Material regeneration, build, and host/contract CTests

When `.mat` sources or shared `.glsl` includes/Filament shaders changed, regenerate materials before compiling (never hand-edit `rhi/materials_data.{h,cpp}`):

```sh
./scripts/build.sh --materials       # incremental .mat edits
./scripts/build.sh --materials-all   # material package version bump or global shader change
```

Build and run host/contract tests with an executable `TMPDIR` outside `/tmp` (in case `/tmp` is `noexec`) and outside the repository root (so license-discovery tests do not traverse the repo `LICENSE`):

```sh
ninja -C build/renderer
ninja -C build/tools

TMP_CTEST="$(mktemp -d "${XDG_CACHE_HOME:-$HOME/.cache}/heaven-ctest-XXXXXX")"
TMPDIR="$TMP_CTEST" ctest --test-dir build/renderer -j8 --output-on-failure -E 'smoke'
TMPDIR="$TMP_CTEST" ctest --test-dir build/tools -j8 --output-on-failure
rm -rf "$TMP_CTEST"
```

## 2. Native GPU smoke suites (Vulkan + OpenGL)

Run Vulkan and OpenGL smoke suites serially. On fractional-scaled Wayland desktops, verify under `SDL_VIDEODRIVER=x11` so logical-to-drawable rounding does not perturb `overlay_render`:

```sh
# Vulkan
env HEAVEN_SMOKE=1 HEAVEN_SMOKE_EXPECT_API=Vulkan SDL_VIDEODRIVER=x11 \
    HEAVEN_DATA=extracted/heaven build/renderer/heaven_benchmark_smoke

# OpenGL fallback (forced via unavailable Vulkan loader path)
env HEAVEN_SMOKE=1 HEAVEN_SMOKE_EXPECT_API=OpenGL SDL_VIDEODRIVER=x11 \
    SDL_VULKAN_LIBRARY=/nonexistent/visual-audit-libvulkan.so \
    HEAVEN_DATA=extracted/heaven build/renderer/heaven_benchmark_smoke
```

Filter a single case during iteration with `HEAVEN_SMOKE_CASE=<case_name>`.

## 3. Feature render test scenes (real-asset + procedural)

Capture and run automated receipt/input/image QA into a fresh timestamped folder under `build/visual-audit/`:

```sh
OUT="build/visual-audit/$(date +%Y%m%d-%H%M%S)"

# Real-asset feature scenes (18 cases)
python3 scripts/visual_audit.py \
    --manifest tests/visual/real_asset_test_scenes.json \
    --api vulkan --data extracted/heaven \
    --binary build/renderer/heaven_benchmark \
    --output "$OUT/real-asset-vulkan"
python3 scripts/render_test_scene_audit.py \
    --manifest tests/visual/real_asset_test_scenes.json \
    --api vulkan --binary build/renderer/heaven_benchmark \
    --output "$OUT/qa-real-asset-vulkan" "$OUT/real-asset-vulkan"

# Procedural feature scenes (87 cases)
python3 scripts/visual_audit.py \
    --manifest tests/visual/render_test_scenes.json \
    --api vulkan --data extracted/heaven \
    --binary build/renderer/heaven_benchmark \
    --output "$OUT/procedural-vulkan"
python3 scripts/render_test_scene_audit.py \
    --manifest tests/visual/render_test_scenes.json \
    --api vulkan --binary build/renderer/heaven_benchmark \
    --output "$OUT/qa-procedural-vulkan" "$OUT/procedural-vulkan"
```

- For narrow single-feature iteration, pass `--case '<regex>'` to `visual_audit.py` and `--partial` to `render_test_scene_audit.py`; run full manifests for refactors, lighting/material changes, or Filament upgrades.
- `scripts/visual_audit.py` uses `--wayland` for `--api vulkan` and `--x11` for `--api opengl`. On fractional-scaled Wayland desktops (e.g. 145%), drawable rounding (`1280x721` vs `1280x720`) can flag `Capture height differs from requested drawable` despite `exit=0`; cross-check with `--api opengl` (`--x11`) or inspect the captures directly.

## 4. Full Heaven scene profile & capture

```sh
# 70-second Vulkan profile (records 60s+ steady timing & schema v2 fallback counters, then exits)
./scripts/run.sh --x11 --profile "$OUT/heaven_vulkan_profile.json" \
    --profile-seconds 70 --width 1280 --height 720 --no-music

# Quick 120-frame full-world tour capture
./scripts/run.sh --x11 --capture "$OUT/heaven_tour.ppm" \
    --capture-frames 120 --camera-tour-time 17 --capture-tour-motion \
    --width 1280 --height 720 --no-music
```

Confirm exit code `0`, zero Vulkan validation/device-loss errors, zero unexpected feature/texture fallback counters, and report:
1. Host/contract CTest counts (`build/renderer` and `build/tools`).
2. Native GPU smoke counts for Vulkan and OpenGL (passed / skipped / failed).
3. Real-asset and procedural render test scene capture + QA results.
4. Full Heaven run metrics (GPU, API, resolution, min/avg/max/1% low FPS, score, exit status).
5. Residual scope limits (e.g. HDR Wayland hardware display vs offscreen capture, untested GPUs/OSes).
