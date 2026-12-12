# Isolated PC 1.01 Wine 11.13 Oracle Runbook

Verified local runtime under `SBGame/.tools/`:
- Wine 11.13 WoW64: `SBGame/.tools/wine-11.13-amd64-wow64/bin/wine`
- Source Wine prefix: `SBGame/.tools/wine-prefix-v11b`
- Pre-staged oracle tree: `SBGame/.tools/original-oracle-v1` (verified `SPEEDBUSTERS.exe` SHA-256 `0298f726b01bca3858d23fb80ffce8d69215d4079ff7f815126847c710d4648a`)
- Host X11 helpers: `SBGame/.tools/wine-oracle-host-bin/`
- Wine-side helpers: `SBGame/.tools/wine-oracle-bin/`

## 1. Stage Disposable `/tmp/sbgame-original-oracle-v1` (CoW Reflink)
From the `SBGame/` checkout root, leave the original installation at `../SpeedBusters/` untouched. Stage a disposable copy (if `/tmp/sbgame-original-oracle-v1` does not already exist):
```sh
cp -a --reflink=auto .tools/original-oracle-v1 /tmp/sbgame-original-oracle-v1
```

## 2. Launch Isolated Original Game Session (Private Xwayland + Cloned Prefix)
Run from `SBGame/` (requires Wayland display access):
```sh
sh tools/wine-oracle/launch-isolated-original-game.sh
```
The launcher:
1. Verifies `/tmp/sbgame-original-oracle-v1/SPEEDBUSTERS.exe` hash.
2. Rebuilds helpers if needed (`build-helpers.sh`, `build-host-input-tools.sh`).
3. Clones `.tools/wine-prefix-v11b` into `/tmp/sbgame-oracle-isolated.XXXXXX/prefix` (CoW).
4. Starts a private `Xwayland` display (`1280x960`) and writes `DISPLAY`, `XAUTHORITY`, `WINEPREFIX`, `WINE`, and `GAME_ROOT` to `/tmp/sbgame-oracle-isolated.XXXXXX/context.txt`.
5. Launches `sb-bypass-intro-loader.exe` and focuses the `Speed Busters` window.

## 3. Capture Live Screenshots & Drive Menus/Races
Source `context.txt` from the active `/tmp/sbgame-oracle-isolated.*` directory:
```sh
CTX=$(ls -td /tmp/sbgame-oracle-isolated.*/context.txt | head -n 1)
set -a; . "$CTX"; set +a

# Ensure focus and capture live X11 pixels (PPM -> PNG)
.tools/wine-oracle-host-bin/focus-x11-wine-window 'Speed Busters'
.tools/wine-oracle-host-bin/capture-x11-game-window /tmp/pc101-screen.ppm
node -e 'const sharp = require("sharp"); sharp("/tmp/pc101-screen.ppm").png().toFile("/tmp/pc101-screen.png");'
```

Useful helpers (all require `DISPLAY`, `XAUTHORITY`, `WINEPREFIX` from `context.txt`):
- Click at client coordinates: `.tools/wine-oracle-host-bin/click-x11-game-window <x> <y>`
- Send X11 key: `.tools/wine-oracle-host-bin/send-x11-key <keysym>`
- Arcade setup & race start:
  - `"$WINE" .tools/wine-oracle-bin/sb-select-arcade-car.exe ...`
  - `"$WINE" .tools/wine-oracle-bin/sb-select-arcade-track.exe ...`
  - `"$WINE" .tools/wine-oracle-bin/sb-start-arcade-race.exe ...`
- Read-only telemetry & state captures:
  - `"$WINE" .tools/wine-oracle-bin/sb-capture-telemetry.exe ...`
  - `"$WINE" .tools/wine-oracle-bin/sb-capture-menu-input-state.exe ...`
  - `"$WINE" .tools/wine-oracle-bin/sb-capture-shop-rating-state.exe ...`
  - `"$WINE" .tools/wine-oracle-bin/sb-capture-economy-state.exe ...`
  - `"$WINE" .tools/wine-oracle-bin/sb-capture-championship-state.exe ...`

## 4. Clean Teardown & Storage Cleanup
Stop the `launch-isolated-original-game.sh` process (`SIGTERM` triggers its `cleanup` trap, stopping only the private `wineserver` and `Xwayland`), then remove only the exact disposable run directory printed by `Oracle artifacts retained: <run_dir>`, the staged `/tmp/sbgame-original-oracle-v1` tree, and any temporary `.ppm` capture after archiving evidence.
