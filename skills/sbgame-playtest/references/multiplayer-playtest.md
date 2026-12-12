# SBGame multiplayer playtest reference

## Rootless Docker N-player playtest (1–6 players)

Reuses an already-built AppImage image (`--image`) or builds one cleanly from an exact `.AppImage` (`--appimage`):

```sh
bash SBGame/tools/playtest/run-docker-playtest.sh \
  --appimage /abs/path/to/SBGame-linux-x64-0.1.0-beta.1.AppImage \
  --pack /abs/path/to/speedbusters-assets.zip \
  --output SBGame/.tools/beta-prep/playtest-3p \
  --players 3 --npc 3 \
  --track California --direction forward --mode arcade-single-race \
  --drive-seconds 25 --auto-drive
```

Useful variants:
- `--image <tag>`: skip image build and reuse an existing `rootless` Docker AppImage container.
- `--manual-drive`: drive using real keyboard presses (`ArrowUp`, horn `KeyH`, `F2` camera cycle) instead of Automatic driving.
- `--mode championship --credits 60000`: test Network Championship mode.
- `--track Nevada --mirror` or `--direction reverse`: test mirrored/reverse layouts (New York reverse is intentionally disallowed per PC 1.01).
- `--until-finish`: keep driving until the race results screen appears (`05-results.png`).

## Host-native local playtest (no Docker)

Requires a built workspace (`cd SBGame && npm run build`) and an active X11/Wayland session:

```sh
node SBGame/tools/playtest/run-local-playtest.mjs \
  --pack SBGame/assets/speedbusters-assets.zip \
  --output SBGame/.tools/beta-prep/local-playtest-2p \
  --players 2 --npc 2 --track Nevada --drive-seconds 20
```

## Verification checklist

After each run, inspect:
1. `playtest-report.json`: `passed: true`, all N players present, `ticksAdvanced > 60` on every player, synchronized race progression.
2. `player-N/summary.json`: `pageErrors: []`, HUD text shows live speed/lap/position changes.
3. Screenshots from at least two different players (`player-1/` and `player-2/`):
   - `01-lobby.png`: all N human drivers listed in roster, all N chat greetings visible, 3D car preview rendered.
   - `02-race-start.png` & `03-mid-race.png`: clean 3D track/cars/HUD, remote players visible on track, no clipped/overlapping UI.
   - `04-camera-alt.png`: `F2` alternate camera angle renders cleanly without geometry clipping.
   - `05-pause-network.png` or `05-results.png`: pause dialog notes network race continues (never freezes remote peers) or results table lists all entrants cleanly.
4. `server.log`: confirms `server:server.started`, `server:client.joined` for all N players, `server:race.started`, and clean shutdown.
