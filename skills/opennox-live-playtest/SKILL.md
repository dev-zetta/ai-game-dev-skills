---
name: opennox-live-playtest
description: >-
  Drive and profile authentic OpenNox desktop Electron gameplay sessions — loading
  real saved characters via native MainMenu/SelChar, multi-directional walking,
  attacking, using abilities, inspecting/equipping/using items in native Inventory,
  toggling Minimap/Spellbook/Menu, visually inspecting PNG captures, and recording
  simultaneous @zetta-app/microprofiler + Chromium Perfetto (contentTracing)
  GPU/CPU traces. Use whenever asked to playtest OpenNox, reproduce an in-game
  issue on a saved character, or profile real gameplay FPS.
license: MIT
---

# OpenNox Live Gameplay Playtesting & Perfetto Profiling

Never treat joining a map and moving the cursor as a playtest. An authentic OpenNox playtest must load the real game flow, move the player across the world (`distanceMoved > 0` verified from world coordinates), exercise combat/abilities/inventory/dialogs, visually inspect screenshots, and capture `@zetta-app/microprofiler` + Chromium Perfetto (`contentTracing` `.pftrace`) traces when diagnosing FPS.

## Workflow

1. **Protect Player Saves & Temporary Storage**
   - Always launch via `node tools/with-project-tmp.mjs` (or `npm run playtest:saved`) so scratch profiles, screenshots, and traces stay inside `temp/tmp/`.
   - `tools/opennox-playtest-driver.ts` clones `~/.config/client/characters` and `quest-characters` into a run-owned `temp/tmp/opennox-playtest-profile-*` directory via Btrfs `COPYFILE_FICLONE` reflinks and deletes the scratch profile on exit—never mutate `~/.config/client/` directly.
   - Leave `OPENNOX_DEV_UI` **unset** when loading saved games (`OPENNOX_DEV_UI=1` overrides `Solo` with a dev launcher instead of opening native `SelChar.wnd`).

2. **Run Autonomous Saved-Game Playthrough or Interactive MCP**
   - Rebuild after client edits (`python3 tools/run-extra-life-check.py extra-life-build npm run build`) so Electron serves fresh `dist/client` with `window.__OPENNOX_PLAYTEST__`.
   - Autonomous playthrough + MicroProfiler + Perfetto `.pftrace`:
     `npm run playtest:saved -- --slot=0 --width=1920 --height=1080 --perfetto --output=temp/tmp/live-playtest`
     (Add `--no-perfetto` for unperturbed HUD FPS measurement without 100 µs V8 stack sampling overhead.)
   - Interactive control via `tools/opennox-playtest-mcp/server.mjs` (`opennox_playtest_start`, `opennox_playtest_load_save`, `opennox_playtest_state`, `opennox_playtest_walk`, `opennox_playtest_inventory`, `opennox_playtest_action`, `opennox_playtest_screenshot`, `opennox_playtest_profile`, `opennox_playtest_stop`).

3. **Exercise & Verify Real Player Verbs**
   - **Saved world & movement:** verify `loadedState.mapName`, multi-directional walking (`MouseRight` held with `modifiers: ['rightButtonDown']` on `mouseMove` so `InputSystem.#reconcilePointerButtons` does not synthesize a button release), and `totalDistanceMoved > 150` world units.
   - **Combat & vanilla shortcuts (`Nox/default.cfg`):** `MouseLeft` attack, `Space` jump, `A`..`G` quickbar slots 1..5, `V` swap weapons, `X` quick health potion, `Tab` minimap (`ToggleMap`), `B` book/abilities, `I` inventory, `Escape` game menu.
   - **Native Inventory:** open (`I` or HUD button), inspect `inventory.items`, hover a populated cell (`>= 500 ms`) to verify native tooltip rendering, left-click (`toggle-equip`) to equip/unequip, right-click (`use`) consumables, and cycle Stats (`9107`), Journal (`9105`), and Paper Doll (`9108`) tabs before closing (`9111`).

4. **Inspect Screenshots, Correlate Traces & Clean Scratch**
   - Read key PNG captures (`01-saved-game-loaded.png`, `02-after-walking.png`, `04-inventory-item-tooltip.png`, `05-inventory-item-toggled.png`, `08-minimap-open.png`) to confirm authentic rendering, equipped items, tooltips, and HUD state.
   - Attribute OpenNox frame/tick spans from `<name>.analysis.json` alongside Chromium GPU/V8/Compositor slices from `<name>.pftrace`, then remove bulky `.pftrace` / `.microprofile.trace.json` scratch files once findings are recorded.

Read [live playtest & Perfetto reference](references/live-playtest-and-perfetto.md) for CLI flags, MCP schemas, XWayland VSync switches, and zero-dependency Perfetto `.pftrace` protobuf analysis.
