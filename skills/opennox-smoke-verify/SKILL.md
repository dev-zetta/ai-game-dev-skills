---
name: opennox-smoke-verify
description: >-
  Build and run OpenNox unit tests, asset/contract audits, campaign simulations,
  multi-client UDP networking checks, Electron media/UI smokes, and Btrfs-aware
  temp storage audits with strict project-local temporary storage and retained
  run evidence. Use after changing OpenNox server ECS systems, client UI/WebGL
  rendering, audio, networking, or asset tools.
license: MIT
---

# OpenNox Isolated Smoke, Audit & Storage Verification

Run from the OpenNox checkout root containing `tools/with-project-tmp.mjs` and `tools/run-extra-life-check.py`. Never use system `/tmp` for builds, `tsx`/Electron caches, screenshots, or reports — wrap every command so `temp/tmp` and `temp/cache` are inherited before Node, `tsx`, or Electron starts.

- **Verify storage discipline first** when adding or editing scripts/tools: run `npm run check:tmp` to confirm `projectTmpFile()` usage and absence of `/tmp` leaks without executing heavy suites.
- **Compile and run unit checks** through `node tools/with-project-tmp.mjs npm run build` and `node tools/with-project-tmp.mjs npm run test:unit` across `common`, `server`, `client`, and `exporter`. Run broad server regressions in their normal isolated test processes rather than forcing a single combined Node process that can hit V8 heap limits.
- **Capture auditable smoke/audit evidence** with `python3 tools/run-extra-life-check.py extra-life-<unique-name> <command...>`. Always pick a fresh `extra-life-*` name per run; the runner refuses name reuse and records `.command.json`, `.log`, `.duration`, and `.exit` under `temp/`.
- **Audit and preserve `temp/` & archives safely:** keep existing `temp/` evidence, retain the newest rollback copy of installed asset archives (reusing byte-identical archives by SHA-256), measure Btrfs usage with `btrfs filesystem du -s --raw temp` (`Total`, `Exclusive`, `Set shared`) rather than equating `du` to physical disk usage, and check `docs/validation/*.json` references into `temp/tmp` before pruning.

Read [verification and storage](references/verification-and-storage.md) for command patterns covering build, contract audits, campaign/UDP multiplayer smokes, Electron media/UI checks, and Btrfs-safe `temp/` maintenance. Report the `extra-life-*` evidence stem, exit code, duration, and key assertions verified.
