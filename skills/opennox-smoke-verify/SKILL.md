---
name: opennox-smoke-verify
description: Build and run OpenNox unit tests, asset/contract audits, campaign simulations, UDP networking checks, and Electron media/UI smokes with strict project-local temporary storage and retained run evidence. Use after changing OpenNox server ECS systems, client UI/WebGL rendering, audio, networking, or asset tools.
license: MIT
---

# OpenNox isolated smoke and audit verification

Run from the OpenNox checkout root containing `tools/with-project-tmp.mjs` and `tools/run-extra-life-check.py`. Never use system `/tmp` for builds, tsx/Electron caches, screenshots, or reports — wrap commands so `temp/tmp` and `temp/cache` are inherited before Node, `tsx`, or Electron starts.

- **Verify storage discipline first** when adding or editing scripts/tools: run `npm run check:tmp` to confirm `projectTmpFile()` usage and absence of `/tmp` leaks without executing heavy suites.
- **Compile and run unit checks** through `node tools/with-project-tmp.mjs npm run build` and `node tools/with-project-tmp.mjs npm run test:unit` across `common`, `server`, `client`, and `exporter`.
- **Capture auditable smoke/audit evidence** with `python3 tools/run-extra-life-check.py extra-life-<unique-name> <command...>`. Always pick a fresh `extra-life-*` name per run; the runner refuses name reuse and records `.command.json`, `.log`, `.duration`, and `.exit` under `temp/`.
- **Preserve artifacts cleanly:** keep existing `temp/` evidence, retain the newest rollback copy of installed asset archives (reusing byte-identical archives by SHA-256), and remove only disposable packaging staging trees after checksum verification passes.

Read [verification and storage](references/verification-and-storage.md) for command patterns covering build, contract audits, campaign/network smokes, and Electron media/UI checks. Report the `extra-life-*` evidence stem, exit code, duration, and key assertions verified.
