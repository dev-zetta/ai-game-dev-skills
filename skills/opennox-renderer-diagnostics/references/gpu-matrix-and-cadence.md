# GPU matrix, Babylon hot paths, and cadence probes

All commands must run from the OpenNox root under project-local temp storage (`node tools/with-project-tmp.mjs` or `python3 tools/run-extra-life-check.py`).

## Babylon 3D hot-path invariants

When optimizing or modifying `packages/client/src/backends/babylon/` and shared lighting:

- **`packages/client/src/backends/babylon/magicPoints.ts`:** reuse typed position/color buffers and static UV/index buffers, upload only the active prefix, set `SubMesh` draw ranges, and update explicit bounds instead of recreating Babylon `Mesh`/`VertexData` per frame.
- **`packages/client/src/backends/babylon/emissiveLayer.ts`:** prefer `getCustomRenderList()` with a reusable array rather than `renderListPredicate`; rebuilding Babylon's observed render list triggers global `_markSubMeshesAsDirty()` material invalidation across the scene.
- **`packages/client/src/renderer/nativeDrawableLight.ts`:** memoize only pure deterministic intensity/fixed-intensity/radius arithmetic. Never cache mutable light ownership, reset metadata, admission order, random flicker state, or the full light field.

## Pixel-identical GPU comparison & 19-suite GPU smoke matrix

Build the harness and run deterministic reference-vs-candidate pixel checks before and after renderer edits:

```sh
# Build and run Babylon heavy-effects pixel comparison (requires 0 over-threshold pixels)
node tools/with-project-tmp.mjs node --import tsx tools/build-babylon-effects-smoke.ts
python3 tools/run-extra-life-check.py extra-life-babylon-effects-gpu \
  npx electron --import tsx tools/babylon-effects-gpu-smoke.ts

# Run the full 19-suite M4 Babylon 3D & Pixi GPU smoke matrix in an isolated virtual Wayland/Xwayland session
python3 tools/run-extra-life-check.py extra-life-m4-gpu-matrix \
  python3 tools/run-m4-gpu-matrix.py
```

Key measurement rules:
- Complete manual particle emission and await shader compilation readiness before capturing **both** reference and candidate frames so cold-start shader compilation is never misread as a visual diff or loosened via tolerances.
- Live AI/random spell scenes exhibit natural short-run FPS variance; treat matched short runs as indicative and rely on deterministic harnesses for pixel proof.
- Separate native Wayland numbers from Xwayland runs (where Xwayland presentation may cap near ~34 FPS even when CPU/GPU frame work drops).

## Cadence diagnostics & `client-settings.json` video control

- **Development movie toggle (`client-settings.json`):** root `client-settings.json` supports `{"playVideos": false}` (loaded by `packages/client/clientSettingsFile.ts` via Electron IPC `opennox:get-client-settings` and `getClientSettings()` in `packages/client/src/electron.ts`; missing file/key defaults to `true`, invalid types throw). When `false`, `useAppController.ts` and `campaignEndingSession.ts` skip startup logos (`wwlogo.webm`, `noxlogo.webm`), MainMenu intro replay (`intro.webm`), and class campaign-ending movies without creating `<video>` media while preserving Legal, MainMenu, campaign completion, and Credits flow. Focused tests (`clientSettingsFile.test.ts`, `legalBootIntegration.test.ts`, `campaignEndingSession.test.ts`) do not substitute for live graphical movie/audio verification when `playVideos: true` behavior is under test.
- **Movie audio ownership:** hidden Main menu background music must stay silent while startup or campaign-ending movies play and resume cleanly after Credits.
- **Intermittent ~1 FPS cadence probing (`docs/native-ui-cadence.md`):** sample public diagnostics (`fps`, `frameLimit`, `drawn`, `backgroundThrottling`, `idleSeconds`) from a 500 ms Electron main-process timer (`Pixi` uses `ticker.maxFPS`; `Babylon` uses `PresentationFrameGate`). Do not add extra renderer RAF listeners, do not inflate campaign-transition timeouts to mask handshake stalls (`lost Begin response retransmits until authoritative Closed`), and never count failed transition diagnostics as movie/campaign acceptance.
