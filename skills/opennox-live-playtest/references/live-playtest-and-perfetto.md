# OpenNox Live Playtest, MCP & Perfetto Reference

## 1. CLI Entry Points (`tools/opennox-playtest-driver.ts`)

```bash
# Full saved-game playthrough (slot 0 = first row in SelChar.wnd) with MicroProfiler + Perfetto .pftrace
node tools/with-project-tmp.mjs node_modules/.bin/electron \
  --no-sandbox --ozone-platform=x11 --disable-gpu-vsync \
  tools/opennox-playtest-driver.ts \
  --play-saved --slot=0 --width=1920 --height=1080 --perfetto \
  --output=temp/tmp/live-saved-playtest

# Unperturbed real-world HUD FPS run (MicroProfiler only, no 100 us V8 CPU sampling overhead)
node tools/with-project-tmp.mjs node_modules/.bin/electron \
  --no-sandbox --ozone-platform=x11 --disable-gpu-vsync \
  tools/opennox-playtest-driver.ts \
  --play-saved --no-perfetto --slot=0 --width=1920 --height=1080 \
  --output=temp/tmp/live-saved-playtest-fps
```

- **Why `--ozone-platform=x11 --disable-gpu-vsync` on Linux Wayland/XWayland?** Prevents XWayland `GetVSyncParametersIfAvailable() failed` from throttling occluded/automated Electron windows to ~1 FPS.
- **Options:** `--slot=<n>` (0-based `SelChar` row), `--width=<px>`, `--height=<px>`, `--backend=babylon|pixi`, `--source-user-data=<dir>` (defaults to `~/.config/client`), `--perfetto` / `--no-perfetto`, `--output=<project-local-dir>`, `--daemon --port-file=<path>`.

## 2. Interactive MCP Tools (`tools/opennox-playtest-mcp/server.mjs`)

| Tool | Purpose |
| --- | --- |
| `opennox_playtest_start` | Launch isolated Electron playtest daemon (`width`, `height`, `backend`, `sourceUserData`, `outputDir`) |
| `opennox_playtest_load_save` | Navigate `MainMenu -> Solo (111) -> SelChar -> Load (502)` for `slotIndex` |
| `opennox_playtest_state` | Read `window.__OPENNOX_PLAYTEST__.getState()` (`mapName`, `playerPos`, `fps`, `rendererApi`, `nativeDialog`, `hud`, `inventory`, `tooltip`, `nearbyEntities`) |
| `opennox_playtest_walk` | Hold `MouseRight` (`rightButtonDown`) toward `(dx, dy)` for `durationMs`; returns `from`, `to`, `distanceMoved`, `hudFps`, and `rafStats` |
| `opennox_playtest_inventory` | `open`, `close`, `hover` (triggers native tooltip), `toggle-equip`, `use`, `stats`, `doll`, `journal` on `itemIndex` |
| `opennox_playtest_action` | `attack`, `jump`, `ability` (`A`..`G`), `spellbook` (`B`), `minimap` (`Tab`), `swap-weapons` (`V`), `quick-health` (`X`), `taunt` (`J`), `options` (`Escape`), `key`, `click` |
| `opennox_playtest_screenshot` | Capture PNG via `webContents.capturePage` (`stayAwake: true`) and return path |
| `opennox_playtest_profile` | `start` / `stop` coordinated `@zetta-app/microprofiler` + Chromium `contentTracing` (`.pftrace`) |
| `opennox_playtest_stop` | Shut down daemon and clean scratch profile |

## 3. Decoding Chromium Perfetto `.pftrace` Captures

Electron 45+ `contentTracing.stopRecording()` writes binary **Perfetto protobuf** (`.pftrace`, `perfetto.protos.Trace` with `TracePacket` field `1`, `TrackEvent` field `11`, `InternedData` field `12`, `TracePacketDefaults` field `59`, `TrackDescriptor` field `60`).

- Open `<name>.pftrace` directly in `https://ui.perfetto.dev/` to inspect `CrBrowserMain`, `CrRendererMain`, `CrGpuMain`, `VizCompositorThread`, and `DedicatedWorker` tracks.
- When `disabled-by-default-v8.cpu_profiler` is enabled, V8 `ProfileChunk` (`nodes`, `samples`, `timeDeltas`) payloads are embedded inside `TrackEvent.debug_annotations` (field `4`) on `CrRendererMain`; note V8 `callFrame.lineNumber` is **0-based** (`lineNumber + 1` in minified bundle files).
- Always delete multi-megabyte `.pftrace` and `.microprofile.trace.json` scratch files after extracting compact metrics (`playtest-report.json` / `<name>.analysis.json`).
