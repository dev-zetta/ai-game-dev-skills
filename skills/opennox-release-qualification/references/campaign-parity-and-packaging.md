# Campaign parity, multiplayer soak, and GPLv3 release packaging

Run all commands from the OpenNox checkout root with project-local temporary storage (`node tools/with-project-tmp.mjs` or `python3 tools/run-extra-life-check.py`).

## Paired campaign lineage & save-parity rules

1. **Continuous fresh-character lineage:** record both `main` and `replay` executions from identical starting saves/inputs at each chapter or arena stage. Normalize only non-deterministic save header timestamps before comparing SHA-256 digests across `quick.noxsave` pairs and structured JSON stage reports.
2. **Independent reload proof:** for terminal Chapter 11 endings (`Con11A`, `War11A`, `Wiz11A`), verify terminal completion receipt `kind=4, classId=<0|1|2>, chapter=0, phase=3` both during live play and from a fresh server/client process reloading the pre-final or last-hit save.
3. **Bounded checkpoint claims:** if an exploratory route pauses at an intermediate save (for example, before clearing an onward hazard), document the exact frame, player/companion HP, inventory, and save digest without claiming downstream chapter completion.
4. **Save codec discipline:** any new ECS/AI runtime state persisted across saves (such as `fightLastSeenFrame` / admission-point recall in `aiSystem.ts`) must update `packages/server/src/save/componentCodecs.ts` and pass stock-map startup/save/restore regression checks.

## Multi-client UDP & release regression gates

```sh
# Full monorepo compile, unit tests, built-client checks, 157-map corpus & session leak smoke
python3 tools/run-extra-life-check.py extra-life-rc-check-tmp npm run check:tmp
python3 tools/run-extra-life-check.py extra-life-rc-build npm run build
python3 tools/run-extra-life-check.py extra-life-rc-unit npm run test:unit
python3 tools/run-extra-life-check.py extra-life-rc-client-build npm run test:client:build
python3 tools/run-extra-life-check.py extra-life-rc-fixtures-types npm run test:client:fixtures:types
python3 tools/run-extra-life-check.py extra-life-rc-maps-157 npm run test:maps:smoke -- --require-map-info
python3 tools/run-extra-life-check.py extra-life-rc-sessions npm run test:sessions:smoke

# M3 multi-client UDP competitive modes (Arena, Elimination, KOTR, CTF, Flagball), Gauntlet & Directory soak
python3 tools/run-extra-life-check.py extra-life-rc-m3-modes node --import tsx tools/m3-multiplayer-modes-smoke.ts
python3 tools/run-extra-life-check.py extra-life-rc-m3-directory node --import tsx tools/m3-directory-soak-smoke.ts
```

## Reproducible Linux x86-64 GPLv3 release packaging

`tools/package-linux-alpha.sh` supports `X.Y.Z`, `-alpha.N`, `-beta.N`, and `-rc.N` versions (`--public` emits both the Linux x86-64 runtime archive and matching GPLv3 source archive built from the exact shipped source set):

```sh
# Run twice independently to prove bit-for-bit reproducibility at pinned GIT_REVISION
python3 tools/run-extra-life-check.py extra-life-pkg-run1 \
  bash tools/package-linux-alpha.sh --public 0.2.0-beta.1 <git-rev>
python3 tools/run-extra-life-check.py extra-life-pkg-run2 \
  bash tools/package-linux-alpha.sh --public 0.2.0-beta.1 <git-rev>
```

Qualification checklist for the generated package:
1. Verify `SHA256SUMS` matches across both independent runs; retain one verified archive set (reusing byte-identical archives by SHA-256) and confirm disposable packaging staging directories under `temp/tmp/opennox-linux-alpha.*` were cleaned up.
2. Extract the runtime tarball into a clean directory under `temp/tmp/`, run `tools/import-nox-assets.mjs` against a read-only stock `Nox/` installation (never bundling proprietary original game assets inside public archives), and run the 157-map corpus check (`--require-map-info`).
3. Verify native `MainBG.wnd` loading persistence (no legacy HTML fallback menu or dev topbar/sidepanel in release mode), 3-class Solo character creation + quicksave/restore, and isolated virtual-Xwayland packaged desktop ending replays (`packages/client/test-build/liveConjurerEndingSmoke.ts` and `tools/warrior-ending-story-observer.ts`) across Conjurer, Warrior, and Wizard.
4. Record final archive paths, byte sizes, SHA-256 digests, and `extra-life-*` evidence logs in a `docs/validation/<milestone>-<rev>-<date>.json` manifest.
