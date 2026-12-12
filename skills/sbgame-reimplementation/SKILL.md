---
name: sbgame-reimplementation
description: Reimplement and verify SBGame gameplay, UI, HUD, rendering, and audio behavior against the original PC 1.01 Speed Busters build using reverse-engineering docs, headless Ghidra 12.1.2, and the isolated Wine 11.13 runtime oracle. Use whenever fixing a bug, matching original UI/HUD visuals, or reimplementing any game mechanic.
license: MIT
---

# SBGame PC 1.01 Reimplementation & Oracle Workflow

Use this skill whenever fixing a bug, matching UI/HUD visuals, or reimplementing any behavior in `SBGame`. The parity target is the installed Windows **Speed Busters PC 1.01** build (`SPEEDBUSTERS.exe` SHA-256 `0298f726b01bca3858d23fb80ffce8d69215d4079ff7f815126847c710d4648a`).

## Required Workflow (Always Follow in Order)

### 1. Check Existing Reverse-Engineering Evidence First
Before launching Ghidra or Wine, search `SBGame/docs/research/reverse-engineering/` and its `generated/*.csv` inventories (or call the `re_search_docs` tool on the `sbgame-oracle` MCP server).
- Index: `SBGame/docs/research/reverse-engineering/README.md`
- Key UI/HUD docs: `MENU_PIPELINE.md`, `MENU_INPUT_ORACLE.md`, `RACE_HUD.md`, `PAUSE_MENU.md`, `ROAD_MAP_ASSISTANCE.md`, `NETWORK_LOBBY.md`, `ARCADE_HALL.md`, `CHAMPIONSHIP_HALL.md`, `MENU_CREDITS.md`
- Key runtime/gameplay docs: `WINE_ORACLE.md`, `ORIGINAL_TELEMETRY.md`, `MECHANICS_POWERTRAIN.md`, `TIRE_CONTACT_AND_TERRAIN.md`, `COLLISION_PIPELINE.md`, `DAMAGE_AND_REPAIR_PIPELINE.md`, `CAMERA_PIPELINE.md`, `SOUND_EVENT_PIPELINE.md`

### 2. Verify Static Binary Truth with Ghidra 12.1.2
When a constant, layout offset, formula, state transition, or UI widget behavior is not yet proven in `docs/research/reverse-engineering/`, inspect the original PC 1.01 binaries (`SPEEDBUSTERS.exe`, `CPA/DLL/menu.dll`, `RenderD3D6.dll`, `Iforce2.dll`) using the verified local headless Ghidra 12.1.2 toolchain (`.tools/ghidra_12.1.2_PUBLIC` + `.tools/jdk-21` + `tools/ghidra/*.java`) or the `sbgame-oracle` MCP tools (`ghidra_decompile`, `ghidra_listing`, `ghidra_xrefs`, `ghidra_read_memory`).
- Read [references/ghidra-commands.md](references/ghidra-commands.md) for exact commands.
- Ghidra projects live in `/tmp/sbgame-ghidra-projects` (Ghidra rejects paths starting with `.`).
- Confirm ambiguous decompiler output with `ExportFunctionListing.java` (byte-accurate x86 assembly).

### 3. Verify Live Behavior & Visuals with the Isolated Wine 11.13 Oracle
Static disassembly and extracted `master.mrc` PNGs alone do not show how `menu.dll` and `SPEEDBUSTERS.exe` composite live screens, hover/focus transitions, animations, or runtime state. Whenever fixing a bug, tuning physics/HUD/camera, or matching UI presentation, run the **isolated PC 1.01 Wine 11.13 WoW64 oracle**:
- Read [references/wine-oracle-runbook.md](references/wine-oracle-runbook.md) for exact setup, launch, screenshot capture, menu navigation, telemetry sampling, and teardown commands.
- Use `SBGame/tools/wine-oracle/launch-isolated-original-game.sh` with a disposable CoW copy at `/tmp/sbgame-original-oracle-v1` (cloned from `.tools/original-oracle-v1` or `SpeedBusters/`).
- Capture real displayed pixels with `.tools/wine-oracle-host-bin/capture-x11-game-window` (or `wine_capture_window` via `sbgame-oracle` MCP) and inspect the PNG side-by-side against SBGame's live Electron screenshot.

### 4. Evidence & Safety Boundaries (Non-Negotiable)
- **Never launch or edit `SpeedBusters/`.** Only run against a disposable `/tmp/sbgame-original-oracle-*` copy whose `SPEEDBUSTERS.exe` matches SHA-256 `0298f726b01bca3858d23fb80ffce8d69215d4079ff7f815126847c710d4648a`.
- **Separate compatibility tooling from original behavior:** dgVoodoo DLLs (`DDraw.dll`, `D3DImm.dll`, `D3D8.dll`, `D3D9.dll`) and `sb-bypass-intro-loader.exe` are compatibility helpers only and are never cited as original game behavior.
- **Cite reproducible proof:** Every recovered constant, layout rule, or behavior change must cite its binary address, `.bsp`/`.bsa`/`habille.bin` record, or Wine capture evidence.
- **Clean disposable scratch:** Always stop the isolated Wine session cleanly and delete disposable `/tmp/sbgame-oracle-isolated.*` and `/tmp/sbgame-decompile*` directories after archiving needed screenshots or notes.
