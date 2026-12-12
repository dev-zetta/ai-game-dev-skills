---
name: opennox-release-qualification
description: >-
  Qualify OpenNox campaign routes, paired save-parity lineages, multi-client UDP
  competitive/Gauntlet/Directory soak suites, and reproducible GPLv3 Linux
  release packages. Use when verifying fresh-character Conjurer/Warrior/Wizard
  campaign progression, normalized .noxsave parity, multiplayer RC gates, or
  building and testing release tarballs.
license: MIT
---

# OpenNox Campaign Parity & Release Qualification

Locate the OpenNox checkout containing `AGENTS.md`, `docs/BETA_RELEASE_PLAN.md`, `tools/package-linux-alpha.sh`, `tools/m3-multiplayer-modes-smoke.ts`, `tools/m3-directory-soak-smoke.ts`, and `docs/validation/`. Follow project-local temp isolation (`node tools/with-project-tmp.mjs` / `python3 tools/run-extra-life-check.py`) on every step.

- **Prove campaign progression with paired normalized save parity:** validate Solo campaign routes across **Conjurer (`Con01A → Con11A`)**, **Warrior (`War01A → War11A`)**, and **Wizard (`Wiz01A → Wiz11A`)** using paired (`main` + `replay`) `quick.noxsave` lineages that match byte-for-byte after timestamp normalization and reproduce terminal Chapter 11 ending receipts (`kind=4, phase=3`) both live and from an independent fresh-process reload. Keep partial route checkpoints strictly bounded — never extrapolate an intermediate map checkpoint to full-chapter or full-campaign completion.
- **Qualify multiplayer, Gauntlet & Server Directory over real loopback UDP:** run multi-client UDP qualification across all 5 competitive modes (Arena, Elimination, King of the Realm, CTF, Flagball), 2-player Co-op Gauntlet progression/warp rewards, Quest character network persistence, and multi-cycle Server Directory lease/reconnect soak suites.
- **Build reproducible dual-run GPLv3 release archives:** invoke `tools/package-linux-alpha.sh --public <VERSION> <GIT_REVISION>` twice independently and confirm byte-identical runtime (`opennox-<ver>-linux-x64-<rev>.tar.gz`), source (`opennox-<ver>-source-<rev>.tar.gz`), and `SHA256SUMS` digests; let staging cleanup remove disposable build trees only after checksum verification passes.
- **Qualify the extracted bundle in a clean environment:** test clean stock `Nox/` asset import (`tools/import-nox-assets.mjs`), the 157-map `--require-map-info` corpus gate, 3-class Solo character creation/quicksave/reload, and isolated virtual-Xwayland desktop ending replays without developer UI chrome leaking into release mode.

Read [campaign parity and packaging](references/campaign-parity-and-packaging.md) for concrete packaging, checksum, clean-import, ending-replay, and UDP multiplayer qualification commands and manifest conventions.
