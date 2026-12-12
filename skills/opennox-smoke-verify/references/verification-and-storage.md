# Verification and storage

## Project-local temporary storage rules

`tsx`, Vite, and Electron create loader/shader/profile caches before user ESM imports execute. Always launch commands via `node tools/with-project-tmp.mjs` (or `npm run with:tmp -- ...`) and default any script output paths via `projectTmpFile()` from `tools/project-tmp.mjs`.

```sh
# Validate temp-path compliance across tools and npm scripts
npm run check:tmp

# Full TypeScript (tsgo + Vite + exporter) build and workspace unit tests
node tools/with-project-tmp.mjs npm run build
node tools/with-project-tmp.mjs npm run test:unit
node tools/with-project-tmp.mjs npm run test:client:build
node tools/with-project-tmp.mjs npm run test:client:fixtures:types
```

When running large server regressions, keep suites in their standard isolated test processes so a single Node worker does not exhaust V8 heap memory.

## Retained-evidence smoke & audit runs

Use `tools/run-extra-life-check.py` whenever running targeted parity audits, campaign simulations, UDP network smokes, or Electron rendering/audio smokes. It automatically injects `tools/with-project-tmp.mjs`, sets `NOX_DATA_PATH` to `./Nox`, and writes immutable run records under `temp/extra-life-<name>.{command.json,log,duration,exit}`:

```sh
# Core server, map corpus, session lifecycle & campaign smokes
python3 tools/run-extra-life-check.py extra-life-server-smoke npm run test:server:smoke
python3 tools/run-extra-life-check.py extra-life-maps-corpus npm run test:maps:smoke -- --require-map-info
python3 tools/run-extra-life-check.py extra-life-sessions-smoke npm run test:sessions:smoke
python3 tools/run-extra-life-check.py extra-life-campaign-smoke npm run test:campaign:smoke
python3 tools/run-extra-life-check.py extra-life-campaign-save npm run test:campaign:save
python3 tools/run-extra-life-check.py extra-life-campaign-net npm run test:campaign:network

# Multi-client UDP competitive modes & Server Directory soak
python3 tools/run-extra-life-check.py extra-life-m3-modes node --import tsx tools/m3-multiplayer-modes-smoke.ts
python3 tools/run-extra-life-check.py extra-life-m3-dir-soak node --import tsx tools/m3-directory-soak-smoke.ts

# Targeted ECS / map / XFER contract audits
python3 tools/run-extra-life-check.py extra-life-triggers npm run audit:triggers:runtime
python3 tools/run-extra-life-check.py extra-life-elevators npm run test:campaign:elevators
python3 tools/run-extra-life-check.py extra-life-audio npm run audit:audio:definitions

# Electron WebGL / audio media smokes
python3 tools/run-extra-life-check.py extra-life-walls-render npm run test:walls:rendering
python3 tools/run-extra-life-check.py extra-life-walls-audio npm run test:walls:audio
```

Check `package.json` and `tools/*-smoke.ts` / `tools/audit-*.ts` for the specific chapter, boss, spell, UI, or protocol smoke matching the touched subsystem.

## Evidence, archive & Btrfs `temp/` hygiene

- Never overwrite or delete existing `temp/extra-life-*` logs or unrelated system `/tmp` files.
- Choose a fresh run name and fresh explicit `--output` paths under `temp/` on every replay.
- `tools/project-tmp.mjs` and `npm run clean` do **not** automatically prune `temp/`. Because `temp/` is ignored by Git, verify whether `docs/validation/*.json` references release bundles, QA saves, or logs under `temp/tmp` (and preserve `temp/rollback/*` plus `temp/cache/re-tools/*`) before any manual reset, and stop active builds/tests/Electron sessions first.
- On Btrfs checkouts, `du` overstates physical block usage across shared extents; measure actual footprint with:
  ```sh
  btrfs filesystem du -s --raw temp
  ```
  Report `Total` (logical referenced), `Exclusive` (unique physical data freed if removed), and `Set shared` separately.
- When validating packaged asset archives, record the archive path and `sha256sum`, reuse byte-identical archives instead of duplicating large files, and delete only disposable packaging staging trees once checksums pass.
