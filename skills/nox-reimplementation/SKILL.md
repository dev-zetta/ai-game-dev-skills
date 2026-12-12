---
name: nox-reimplementation
description: >-
  Verify original Nox engine, UI, rendering, audio, and network behavior before
  implementing or fixing code in OpenNox. Use for every gameplay, UI, renderer,
  audio, protocol, or asset parity task using old/ Go/C sources, standalone
  project-local Ghidra 12.2 on Nox/Game.exe, and isolated Wine + Xephyr probes.
license: MIT
---

# Original Nox Reimplementation & Parity Verification

Locate the OpenNox checkout containing `AGENTS.md`, `packages/`, and the ignored reference trees (`old/`, `assets/`, `Nox/`). This skill enforces **AGENTS.md Rule #1**: never guess original Nox mechanics or invent ad-hoc HTML fallback UI — always establish the original contract from evidence before changing TypeScript, Vue UI, or WebGL code.

## 3-Tier Evidence Hierarchy

1. **Tier 1 — Decompiled Go/C port & exported assets (always first):** Search `old/src/` and `old/src/legacy/*.c` for function names, `sub_XXXXXX` addresses, window script names (`MainBG.wnd`, `SelChar.wnd`, etc.), or string keys (`MainBG.wnd:Loading`, `GUISave.c:...`). Cross-check exported layouts in `assets/ui.zip` (`gui/*.json`), `assets/things.json`, shared constants in `packages/common/src/core/constants.ts`, and read-only `Nox/` scripts.
2. **Tier 2 — Standalone project-local `objdump` & Ghidra 12.2 on `Nox/Game.exe`:** When `old/` is incomplete, ambiguous, or may diverge from the binary, disassemble or decompile `Nox/Game.exe` strictly read-only (`sha256sum` verified before and after) using the checkout's standalone toolchain under `temp/cache/re-tools/` (JDK `temp/cache/re-tools/jdk-25/jdk-25.0.5+8`, Ghidra `temp/cache/re-tools/ghidra-12.2/ghidra_12.2_PUBLIC/support/analyzeHeadless`) via `node tools/with-project-tmp.mjs python3 tools/nox-re-mcp/decompile.py <hex-addr>` — never a global JDK or Ghidra install.
3. **Tier 3 — Controlled Wine probe on private `Xephyr` (`640x480x16`):** When visual layout, frame timing, input focus, or audio behavior must be observed at runtime, run `Nox/Game.exe` inside an isolated `WINEPREFIX` and private `Xauthority` under `temp/tmp/<run-name>/` on an owned `640x480x16` `Xephyr` display without mutating `Nox/`, the host display, or `~/.wine`.

## Standalone Local MCP Server (`tools/nox-re-mcp/`)

When `tools/nox-re-mcp/server.mjs` is wired or available, prefer its bounded read-only tools:
- `nox_lookup_old_symbol` — search `old/src/` and `old/src/legacy/`
- `nox_inspect_wnd` — inspect `gui/<name>.json` from `assets/ui.zip`
- `nox_disasm_exe` — bounded Intel-syntax `objdump` disassembly of `Nox/Game.exe`
- `nox_decompile_exe` — bounded project-local Ghidra 12.2 decompilation of `Nox/Game.exe`

Read [evidence tiers and probes](references/evidence-tiers-and-probes.md) for exact commands, `sha256sum` read-only guards, and temp isolation flags. Record exact `old/src/...` file/line citations, `sub_XXXXXX` addresses, `.wnd` resource IDs, and retained probe paths in docs and commit messages.
