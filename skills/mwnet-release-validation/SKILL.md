---
name: mwnet-release-validation
description: Build, test, and validate TES3MP / MWNet changes with disk-backed temporary storage, native/control/sanitizer suites, and isolated Docker rendered-gameplay, recovery, and 16-peer/directory-outage gates. Use whenever building, testing, auditing, or qualifying MWNet client, server, discovery, or packaging changes.
license: MIT
---

# MWNet / TES3MP validation and release gates

Locate the TES3MP / MWNet checkout containing `AGENTS.md`, `RELEASE_GATES.md`, `CI/with_disk_tmp.sh`, and `CI/mwnet_temp.py`. Follow the repository's disk-scratch and immutable-evidence rules on every command.

- **Never use RAM-backed `/tmp`:** wrap every build, test, packaging, archive extraction, and Python/compiler command in `bash CI/with_disk_tmp.sh <command...>` (or export `TMPDIR`/`TMP`/`TEMP` from `python3 CI/mwnet_temp.py --print-root`). Never touch system `/tmp` mounts or delete unrelated `/tmp` files.
- **Match validation depth to changed trust boundaries:** run native unit/integration, Lua API, control-boundary (`CI/test_mwnet_*.py`), and sanitizer/fuzz checks for codec, auth, transport, authority, persistence, discovery, or packaging edits (`RELEASE_GATES.md`).
- **Qualify candidates inside isolated Docker gates on persistent disk:** use `CI/run_mwnet_gameplay_container.sh` (unattended rendered gameplay against canonical ESMs read-only), `CI/run_mwnet_recovery_container.sh` (quiescent snapshot/WAL backup/upgrade/rollback), and `CI/run_mwnet_overnight_container.sh` (16-peer + directory-outage preflight and 8-hour sustained run).
- **Preserve historical and failed evidence:** never overwrite existing run directories, never relabel failed or interrupted receipts as passed, never edit `Audit verdict.md` unless explicitly asked, and keep private `.mwnet-tmp.<output-name>.*` scratch intact until detached containers exit.

Read [containers and gates](references/containers-and-gates.md) for concrete commands, commit/procedure pinning flags, scratch lifecycle, and publication redaction rules. State the exact tested runtime commit, procedure commit, active gates passed, and out-of-scope claims (such as untested platforms or populated 16-player capacity).
