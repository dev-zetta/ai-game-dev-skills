---
name: nox-reimplementation
description: Verify original Nox engine, UI, rendering, audio, and network behavior before implementing or fixing code in OpenNox. Use for gameplay, UI, renderer, audio, protocol, or asset parity tasks using decompiled Go/C sources, project-local Ghidra on Nox/Game.exe, and isolated Wine + Xephyr probes.
license: MIT
---

# Original Nox reimplementation and parity verification

Locate the OpenNox checkout containing `AGENTS.md`, `packages/`, and the ignored reference trees (`old/`, `assets/`, `Nox/`). Never guess original Nox mechanics or invent ad-hoc HTML fallback UI — establish the original contract from evidence before changing TypeScript, Vue UI, or WebGL code.

1. **Tier 1 — Decompiled Go/C port and exported assets (always first):** Search `old/src/` and `old/src/legacy/*.c` for function names, `sub_XXXXXX` addresses, window script names (`*.wnd`), or string keys. Cross-check exported layouts in `assets/ui.zip` (`gui/*.json`), `assets/things.json`, and read-only `Nox/` scripts.
2. **Tier 2 — Project-local `objdump` and headless Ghidra on `Nox/Game.exe`:** When `old/` is incomplete, ambiguous, or may diverge from the binary, disassemble or decompile `Nox/Game.exe` read-only using the checkout's standalone toolchain under `temp/cache/re-tools/` (never a global JDK or Ghidra install, and never modifying `Nox/Game.exe`).
3. **Tier 3 — Isolated Wine + `Xephyr` runtime probe:** When visual layout, frame timing, focus, or audio behavior cannot be proven statically, observe `Nox/Game.exe` inside a disposable `WINEPREFIX` under `temp/tmp/<run-name>/` on a private `640x480x16` `Xephyr` display without touching the host display or `~/.wine`.
4. **Use the local MCP helper when available:** If `tools/nox-re-mcp/server.mjs` is wired or present, prefer `nox_lookup_old_symbol`, `nox_inspect_wnd`, `nox_disasm_exe`, and `nox_decompile_exe` for bounded read-only lookups.

Read [evidence tiers and probes](references/evidence-tiers-and-probes.md) for exact commands, `sha256sum` read-only guards, and temp isolation flags. Record exact `old/src/...` file/line citations, `sub_XXXXXX` addresses, `.wnd` resource IDs, and retained probe paths in docs and commit messages.
