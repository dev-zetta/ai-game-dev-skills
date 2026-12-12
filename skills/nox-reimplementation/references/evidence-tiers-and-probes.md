# Evidence tiers and probes

Run all commands from the OpenNox repository root. Never modify files inside `Nox/` or `old/`, and keep all temporary files and Java/Wine state inside `temp/` via `node tools/with-project-tmp.mjs`.

## Tier 1 — `old/` sources and exported UI/assets

Search decompiled C/Go references and window identifiers:

```sh
grep -rnE "sub_4A24C0|MainBG\.wnd" old/src/
```

Inspect exported `.wnd` JSON definitions inside `assets/ui.zip`:

```sh
python3 -c "import zipfile; z=zipfile.ZipFile('assets/ui.zip'); print(z.read('gui/mainbg.json').decode())"
```

Verify object definitions, XFER properties, and constants against `assets/things.json` and named shared constants in `packages/common/src/core/constants.ts` (never hardcode grid magic numbers such as `23`, `46`, or `11.5`).

## Tier 2 — Read-only `objdump` and project-local Ghidra

Pin `sha256sum Nox/Game.exe` before and after any binary inspection to guarantee read-only handling.

Quick Intel-syntax disassembly of a bounded address range:

```sh
objdump -d -M intel --start-address=0x004a24c0 --stop-address=0x004a2560 Nox/Game.exe
```

Headless decompilation using the checkout's standalone JDK (`temp/cache/re-tools/jdk-25/*`) and Ghidra 12.2 (`temp/cache/re-tools/ghidra-12.2/*`):

```sh
node tools/with-project-tmp.mjs python3 tools/nox-re-mcp/decompile.py 0x004a24c0
```

When invoking `analyzeHeadless` directly:
- Keep `JAVA_HOME`, `-Duser.home`, `-Djava.io.tmpdir`, and `-Djava.util.prefs.userRoot` strictly inside `temp/`.
- Reuse an existing analyzed project (`-process Game.exe -noanalysis -readOnly`) whenever present rather than re-analyzing the executable from scratch.

## Tier 3 — Isolated `Xephyr` (`640x480x16`) + Wine runtime probe

1. Allocate a fresh directory `temp/tmp/<run-name>/` with a private `WINEPREFIX` and `Xauthority` cookie.
2. Start a private nested X server without TCP listeners:

```sh
/usr/bin/Xephyr -displayfd 3 -screen 640x480x16 -nolisten tcp -noreset -br -auth "$PRIVATE_AUTH" -dpi 96 3>"$DISPLAY_FILE"
```

3. Run `/usr/bin/wine` with `WINEPREFIX="$PRIVATE_PREFIX"`, `DISPLAY=":$DISPLAY_NUM"`, and `XAUTHORITY="$PRIVATE_AUTH"` against a read-only view or disposable copy of `Nox/Game.exe`.
4. Capture screenshots/logs into `temp/tmp/<run-name>/` (or `docs/validation/` when recording permanent evidence) and terminate only the `wine` and `Xephyr` PIDs started by the probe.

## Citation checklist

Every parity fix or feature description should cite:
- `old/src/...` file and line range, or `Nox/Game.exe` `sub_XXXXXX` virtual address.
- `assets/ui.zip` / `.wnd` window and child control IDs or string-table keys.
- Retained decompilation or Wine capture artifact path when Tier 2 or Tier 3 was required.
