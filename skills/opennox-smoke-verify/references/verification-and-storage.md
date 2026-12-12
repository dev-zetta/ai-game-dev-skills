# Verification and storage

## Project-local temporary storage rules

`tsx`, Vite, and Electron create loader/shader/profile caches before user ESM imports execute. Always launch commands via `node tools/with-project-tmp.mjs` (or `npm run with:tmp -- ...`) and default any script output paths via `projectTmpFile()` from `tools/project-tmp.mjs`.

```sh
# Validate temp-path compliance across tools and npm scripts
npm run check:tmp

# Full TypeScript (tsgo + Vite + exporter) build and workspace unit tests
node tools/with-project-tmp.mjs npm run build
node tools/with-project-tmp.mjs npm run test:unit
```

## Retained-evidence smoke & audit runs

Use `tools/run-extra-life-check.py` whenever running targeted parity audits, campaign simulations, UDP network smokes, or Electron rendering/audio smokes. It automatically injects `tools/with-project-tmp.mjs`, sets `NOX_DATA_PATH` to `./Nox`, and writes immutable run records under `temp/extra-life-<name>.{command.json,log,duration,exit}`:

```sh
# Core server & campaign progression smokes
python3 tools/run-extra-life-check.py extra-life-server-smoke npm run test:server:smoke
python3 tools/run-extra-life-check.py extra-life-campaign-smoke npm run test:campaign:smoke
python3 tools/run-extra-life-check.py extra-life-campaign-save npm run test:campaign:save
python3 tools/run-extra-life-check.py extra-life-campaign-net npm run test:campaign:network

# Targeted ECS / map / XFER contract audits (examples from package.json)
python3 tools/run-extra-life-check.py extra-life-triggers npm run audit:triggers:runtime
python3 tools/run-extra-life-check.py extra-life-elevators npm run test:campaign:elevators
python3 tools/run-extra-life-check.py extra-life-audio npm run audit:audio:definitions

# Electron WebGL / audio media smokes
python3 tools/run-extra-life-check.py extra-life-walls-render npm run test:walls:rendering
python3 tools/run-extra-life-check.py extra-life-walls-audio npm run test:walls:audio
```

Check `package.json` and `tools/*-smoke.ts` / `tools/audit-*.ts` for the specific chapter, boss, spell, UI, or protocol smoke matching the touched subsystem.

## Evidence & archive hygiene

- Never overwrite or delete existing `temp/extra-life-*` logs or unrelated system `/tmp` files.
- Choose a fresh run name and fresh explicit `--output` paths under `temp/` on every replay.
- When validating packaged asset archives, record the archive path and `sha256sum`, reuse byte-identical archives instead of duplicating large files, and delete only disposable staging trees once checksums pass.
