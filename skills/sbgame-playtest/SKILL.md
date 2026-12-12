---
name: sbgame-playtest
description: Playtest SBGame end-to-end as one or multiple local players (1-6 Electron clients) in isolated rootless Docker containers or on the host desktop. Use when verifying gameplay flows, multiplayer lobby/chat/ready/sync, HUD readability, camera views, visual regressions, or driving races directly.
license: MIT
---

# SBGame playtest

Use this skill to boot and play SBGame directly—solo or with **2 to 6 simultaneous Electron players** against one authoritative server—using the checked-in harness under `SBGame/tools/playtest/`.

## Workflow

1. **Choose the isolation mode**
   - **Multi-player or packaged AppImage QA (preferred):** run `SBGame/tools/playtest/run-docker-playtest.sh` on the `rootless` Docker context. Each player runs in its own read-only container with private Xvfb (`1280x800`), Chromium sandbox + Seccomp, and an internal bridge network—preventing window focus clashes and host profile pollution.
   - **Fast single- or dual-player GPU check on host:** run `SBGame/tools/playtest/run-local-playtest.mjs` against a built workspace (`npm run build`) with isolated per-player `--user-data-dir` profiles.
2. **Reuse an existing verified asset pack and container image**
   - Point `--pack` at an existing canonical PC 1.01 ZIP (SHA-256 `00826702…`) or the workspace archive (`SBGame/assets/speedbusters-assets.zip`). Never copy assets into Git or commit screenshots.
   - Pass `--image <existing-appimage-tag>` when a matching AppImage Docker image already exists in `rootless` Docker; otherwise pass `--appimage /abs/path/to/SBGame-linux-x64-*.AppImage` to build once and reuse.
3. **Exercise real player verbs**
   - Let every player create a fresh driver, configure controls/video, join via Multiplayer → Direct Join, exchange lobby chat messages, verify all N players appear in the roster, select distinct cars (in Arcade), ready up, and drive (`--auto-drive` or `--manual-drive` with real `ArrowUp`, horn `KeyH`, and `F2` camera cycling).
   - Use `--mode championship` to test Network Championship session credits and Shop, `--mirror` or `--direction reverse` for layout variants, and `--until-finish` to reach race results.
4. **Visually inspect captured screenshots and telemetry**
   - Always inspect per-player screenshots (`01-lobby.png`, `02-race-start.png`, `03-mid-race.png`, `04-camera-alt.png`, `05-pause-network.png` or `05-results.png`) and `playtest-report.json` / `player-N/summary.json`.
   - Confirm zero renderer `pageErrors`, synchronized advancing HUD ticks across all players, visible remote cars, legible HUD/overlay contrast, and clean exit code `0`.
5. **Clean up disposable scratch**
   - Write playtest outputs under ignored `SBGame/.tools/beta-prep/` (or `/tmp/`), inspect results, and remove bulky scratch directories once evidence is recorded.

Read [multiplayer playtest reference](references/multiplayer-playtest.md) for exact CLI invocations, options, and verification checks.
