---
name: arcanum-oracle-audit
description: >-
  Validate OpenArcanum UI layouts, widget coordinates, sub-dialogs, and gameplay
  mechanics against the original Arcanum.exe using reverse-engineering docs, the
  local Ghidra headless project, and the isolated Wine 800x600 oracle harness.
  Use before claiming parity or completeness for any Arcanum UI screen or game rule.
license: MIT
---

# Arcanum Ghidra + Wine Oracle Parity Audit

Use this skill whenever implementing, reviewing, or auditing OpenArcanum UI
screens, HUD widgets, menus, script opcodes, or gameplay mechanics for parity
with the original Arcanum 1.0.7.4 executable.

## Prerequisites & Local Tooling

All reverse-engineering tools and game working copies stay local under ignored
`OpenArcanum/local-data/tools/` and `OpenArcanum/local-data/reference/oracle/`
(see `OpenArcanum/docs/ORACLE.md`). Check existing `OpenArcanum/docs/ORIGINAL_*.md`
notes first before launching new Ghidra or Wine runs.

1. **Check local installation**:
   - Ghidra 12.1.4 + JDK 21: `OpenArcanum/scripts/oracle/ghidra.sh`
   - Wine 11.0 Staging: `OpenArcanum/scripts/oracle/wine.sh --version`
   - Pre-analyzed Ghidra project:
     `OpenArcanum/local-data/reference/oracle/ghidra-projects/Arcanum-a07f9ac1bb5a.gpr`
2. **If missing on a fresh host**, install locally inside `local-data/tools/` (never system-wide):
   ```sh
   cd OpenArcanum
   python3 scripts/oracle/install-ghidra.py
   bash scripts/oracle/install-wine.sh
   python3 scripts/oracle/oracle.py init --source ../Arcanum
   python3 scripts/oracle/oracle.py ghidra
   ```
3. Always wrap commands with `node scripts/with-local-tmp.mts` so temporary files
   stay in `local-tmp/`, and run heavy Ghidra or Wine jobs sequentially.

## Phase 1 — Ghidra Static Analysis (`Arcanum.exe`)

Run headless scripts against the already-analyzed project with `-noanalysis`
(seconds instead of minutes):

```sh
cd OpenArcanum
node scripts/with-local-tmp.mts bash scripts/oracle/ghidra.sh --headless \
  local-data/reference/oracle/ghidra-projects Arcanum-a07f9ac1bb5a \
  -process Arcanum.exe -noanalysis \
  -scriptPath scripts/oracle \
  -postScript ExportUiAudit.java local-data/research/<date>-ui-audit
```

Verify in the output JSON/C files:
- Exact `.art` / `.bmp` / `.mes` filenames referenced by each UI subsystem.
- XREF function addresses, window/widget rectangle coordinates (`x, y, w, h`),
  button states, hotkeys, and sub-dialogs.
- Keep all decompiled C and raw dumps in ignored `local-data/research/`.

## Phase 2 — Live Wine Oracle Capture (`Arcanum.exe` at 800×600)

Launch the isolated Xvfb + Wine desktop, navigate with `--backend win32`, and
capture reference screenshots:

```sh
cd OpenArcanum
node scripts/with-local-tmp.mts python3 scripts/oracle/oracle.py launch
node scripts/with-local-tmp.mts python3 scripts/oracle/oracle.py capture <name> --note "<note>"
node scripts/with-local-tmp.mts python3 scripts/oracle/oracle.py input --backend win32 --key <Key>
node scripts/with-local-tmp.mts python3 scripts/oracle/oracle.py stop
node scripts/with-local-tmp.mts python3 scripts/oracle/oracle.py verify-source
```

- Always observe the captured PNG before sending the next input.
- Use `oracle.py compare <ref.png> <impl.png> --reference-box ... --implementation-box ...`
  for matched pixel-diff inspection.
- Never modify the read-only `../Arcanum` reference installation; always finish
  with `stop` and `verify-source`.

## Phase 3 — Parity Matrix & Gap Report

Produce an evidence-backed report listing:
1. Every UI screen, dialog, or rule discovered in `Arcanum.exe` (executable SHA-256, Ghidra XREFs + Wine capture hashes).
2. Status in OpenArcanum (`Match`, `Partial`, `Missing`, `Broken`).
3. Exact coordinate, widget, font, tooltip, hotkey, and behavior deltas.
4. Prioritized implementation checklist. Never commit decompiled retail C, Ghidra databases, Wine saves, or captured retail screenshots.

## MCP Server

The local stdio MCP server `OpenArcanum/scripts/oracle/oracle-mcp-server.mts`
(`openarcanum-oracle`) exposes `oracle_status`, `ghidra_ui_audit`,
`ghidra_decompile`, and `oracle_wine_command` for direct tool calls.
