# AI Game Dev Skills

A portable, context-budget-friendly Antigravity plugin and Codex skill/MCP collection for game architecture, AI, save systems, playtesting, renderer performance, SSD wearout/storage conservation, binary/engine parity reimplementation, isolated release validation, and a lean game-dev-curated fork of **ECC** (17 engineering skills, 16 focused subagents, and a zero-dependency local memory MCP server). Includes shared engine-agnostic skills alongside project profiles for **OpenArcanum**, **SBGame**, **OpenNox**, **Uniginex (HeavenBench)**, and **TES3MP (MWNet)**.

## Install in Codex

The dedicated mode, introduced in v2.3.0, copies the selected bundled skills into Codex's `.agents/skills` directory and registers **`game-dev-memory`** and **`cpp-clangd`** in Codex TOML configuration. It requires Python 3.11+ and preserves unrelated configuration text. Both MCP servers need Node 18+ at runtime; semantic C++ tools also need `clangd`.

```sh
# Preview all changes first; this does not create files or backups.
python3 install.py --install-codex --profile core --dry-run

# Apply the same plan when ready. Repeating it is a no-op if nothing changed.
python3 install.py --install-codex --profile core

# Alternatively, install a complete project-specific selection locally.
python3 install.py --install-codex --codex-project /path/to/TES3MP --profile tes3mp --dry-run

# Preview rollback of the latest user-scope installation/update.
python3 install.py --install-codex --rollback --dry-run
```

Use `--codex-home DIR` to target a different Codex configuration directory. User skills still default to `~/.agents/skills`; use `--dest DIR` as well for a fully isolated user-scope install. Project mode defaults to `<project>/.codex/config.toml` and `<project>/.agents/skills` and does not mark the project trusted.

`--profile tes3mp` selects this repository's skills. The separate `--codex-profile NAME` selects `$CODEX_HOME/NAME.config.toml`, using the Codex 0.134.0+ profile convention. The two flags have different purposes.

See **[Codex setup, CachyOS prerequisites, portability, updates, rollback, and tests](docs/codex.md)** for complete instructions, conflict handling, optional project MCPs, and an isolated test recipe. The existing Antigravity and standalone skill commands below retain their behavior.

## Install in Antigravity

Clone the repository to a stable directory on each PC (for example `~/dev/ai-game-dev-skills`) and run `install.py` with Python 3.10 or newer (3.11+ for the Codex mode).

### Recommended setup (Antigravity plugin + per-workspace engine profiles)

Install the lean global Antigravity plugin (`core` profile = 29 shared skills + 16 game-dev subagents + always-on SSD storage rule + zero-dependency `game-dev-memory` & `cpp-clangd` MCPs, plus optional project oracle/RE MCPs), and copy only each project's engine-specific skills into `<project>/.agents/skills`:

```sh
# 1. Global Antigravity plugin (~/.gemini/config/plugins/ai-game-dev-skills)
#    Includes 29 core skills, 16 game-dev subagents, SSD storage rule, and game-dev-memory + cpp-clangd MCPs.
#    Optionally wire project-local Ghidra/Wine oracle & RE MCPs with --openarcanum-root / --sbgame-root / --opennox-root.
python3 install.py --install-plugin --profile core \
  --openarcanum-root /path/to/Arcanum/OpenArcanum \
  --sbgame-root /path/to/UbiSoft/SBGame \
  --opennox-root /path/to/opennox

# 2. Per-workspace engine-specific skills (real copies for sandbox readability & zero cross-project bloat)
python3 install.py --profile openarcanum --engine-only --dest /path/to/Arcanum/.agents/skills  --copy --overwrite
python3 install.py --profile sbgame      --engine-only --dest /path/to/UbiSoft/.agents/skills  --copy --overwrite
python3 install.py --profile opennox     --engine-only --dest /path/to/opennox/.agents/skills  --copy --overwrite
python3 install.py --profile uniginex    --engine-only --dest /path/to/uniginex/.agents/skills --copy --skip-existing --git-exclude
python3 install.py --profile tes3mp      --engine-only --dest /path/to/TES3MP/.agents/skills   --copy --skip-existing --git-exclude
```

- **Why `--install-plugin --profile core` + `--engine-only` per workspace?** It replaces the full 48-skill / 72-agent upstream `ecc` plugin (~11,000+ tokens) with a ~3,500-token global harness tailored to TypeScript/Electron, C++/CMake, Python tooling, and game engines—keeping every project comfortably well below Antigravity's 20,000-token customization budget.
- Pass `--copy --overwrite` when installing into `<project>/.agents/skills` so workspace-sandboxed tool runners can read `SKILL.md` and `references/*` without traversing symlinks outside the repo root.
- Pass `--no-ecc` if you want to omit the 17 curated ECC engineering skills from a `core` or `all` install.
- Pass `--git-exclude` when installing untracked skills into a Git checkout so their paths are added to `<project>/.git/info/exclude`.
- Pass `--install-rule <file>` (repeatable) to sync the `<!-- storage-policy:start/end -->` SSD wearout & space conservation rule block into global or workspace agent instruction files (`~/.codex/AGENTS.md`, `CLAUDE.md`, etc.).

On Windows, run `py -3 install.py`.

## Profiles and skill map

| Profile | Included skills | Purpose |
|---|---|---|
| `core` (29 skills) | **Game-dev (12):** `ai-behavior-trees-utility-ai`, `cpp-fuzzing-sanitizers`, `electron-game-runtime`, `game-architecture-review`, `game-playtest`, `game-ui-frontend`, `performance-optimization`, `save-systems`, `ssd-storage-conservation`, `typescript-realtime-performance`, `web-game-foundations`, `webgpu-webgl-vulkan-optimization`<br>**Curated ECC (17):** `agent-introspection-debugging`, `architecture-decision-records`, `conventional-commit-review`, `council`, `cpp-coding-standards`, `cpp-testing`, `docker-patterns`, `e2e-testing`, `error-handling`, `iterative-retrieval`, `production-audit`, `security-review`, `strategic-compact`, `tdd-workflow`, `unified-memory`, `verification-loop`, `vue-patterns` | Shared engine-agnostic architecture, Electron/WebGPU/Vulkan/V8 performance, C++ fuzzing & sanitizers, SSD conservation, AI/saves/UI/playtesting, and lean ECC engineering workflows (C++ Core Guidelines & CTest/GTest, Vue 3, Docker, security & production audits, TDD, Playwright E2E, verification loop, memory vault, ADRs, commit review, strategic compaction) |
| `openarcanum` | `core` + `arcanum-oracle-audit`, `openarcanum-playtest-perfetto`, `openarcanum-smoke-verify`, and 26 `pixijs*` skills (with concise frontmatter descriptions) | OpenArcanum Arcanum 1.0.7.4 Ghidra 12.1.4 + Wine 11.0 800×600 Oracle parity audit, live interactive WebGPU playtesting & Google Perfetto (`trace_processor_shell` PerfettoSQL) profiling, `local-tmp` V8/prlimit memory-capped test isolation, 3-lane MicroProfiler, clean-profile AppImage qualification, and PixiJS v8 renderer workflows |
| `sbgame` | `core` + `sbgame-microprofiler`, `sbgame-playtest`, `sbgame-reimplementation`, `sbgame-renderer-profiling` | SBGame original PC 1.01 3-tier parity (RE docs, Ghidra 12.1.2, isolated Wine 11.13 oracle), 8-lane MicroProfiler, 1–6 player rootless Docker/desktop playtesting, and Babylon.js WebGPU/WebGL2 renderer qualification |
| `opennox` | `core` + `nox-reimplementation`, `opennox-live-playtest`, `opennox-microprofiler`, `opennox-smoke-verify`, `opennox-renderer-diagnostics`, `opennox-release-qualification` | Original Nox 3-tier parity verification, live saved-game Electron gameplay automation & Perfetto `.pftrace` profiling, multi-lane MicroProfiler (`@zetta-app/microprofiler`), `temp/`-isolated smokes & Btrfs storage checks, PixiJS/Babylon 3D GPU matrix diagnostics, and paired `.noxsave` campaign/UDP/GPLv3 release qualification |
| `uniginex` | `core` + `heavenbench-verify` | HeavenBench Filament `.mat` regeneration, CTest contract checks, serial Vulkan/OpenGL GPU smoke, 105 visual audit scenes, and tour profiling |
| `tes3mp` | `core` + `mwnet-release-validation`, `mwnet-lua-sol2-api`, `mwnet-net-protocol-sync` | TES3MP / MWNet disk-backed scratch (`CI/with_disk_tmp.sh`), isolated Docker rendered gameplay, WAL/snapshot recovery, 16-peer/outage gates, `sol2`/Lua API compatibility & fail-closed `*Intent` boundaries, and Protocol 13 / `GameNetworkingSockets` sync |
| `all` | All 72 bundled skills | Full collection |

## Curated game-dev subagents (`agents/`, 16 agents)

Forked from ECC and pruned to the languages and roles used across these game codebases:

- **Architecture & Planning:** `architect`, `planner`
- **Code Review:** `code-reviewer`, `typescript-reviewer`, `vue-reviewer`, `cpp-reviewer`, `python-reviewer`, `security-reviewer`, `silent-failure-hunter`
- **Build & Cleanup:** `build-error-resolver` (TS/Electron), `cpp-build-resolver` (C++/CMake), `refactor-cleaner`
- **Performance & Verification:** `performance-optimizer`, `tdd-guide`, `pr-test-analyzer`, `e2e-runner` (Playwright/Electron)

## Bundled MCPs (`mcp/`)

- **`game-dev-memory` (`mcp/memory/memory-mcp.mjs`)**: Zero-dependency Node 18+ stdio MCP server forked from ECC's memory vault (`memory_save`, `memory_search`, `memory_read`, `memory_doctor`). Uses an inline strict JSON Schema validator so no `npm install` or `node_modules` is required.
- **`cpp-clangd` (`mcp/clangd/clangd-mcp.mjs`)**: Zero-dependency Node 18+ stdio MCP server bridging `clangd` LSP for semantic C/C++ navigation (`cpp_status`, `cpp_symbol_search`, `cpp_document_symbols`, `cpp_definition`, `cpp_references`, `cpp_hover`, `cpp_diagnostics`). Spawns `clangd` lazily on first C++ query and auto-discovers `compile_commands.json` per repository (`--no-clangd` to omit). On each machine, install `clangd` (CachyOS/Arch: `sudo pacman -Syu --needed clang`; Debian/Ubuntu: `sudo apt install clangd`; macOS: `brew install llvm`; Windows: `winget install LLVM.LLVM`) and configure CMake with `-DCMAKE_EXPORT_COMPILE_COMMANDS=ON`.
- **Project-specific Oracle / RE templates (`mcp/templates/`)**:
  - `openarcanum-oracle.json` → `<OpenArcanum>/scripts/oracle/oracle-mcp-server.mts`
  - `openarcanum-playtest.json` → `<OpenArcanum>/scripts/playtest/playtest-mcp-server.mts`
  - `sbgame-oracle.json` → `<SBGame>/tools/oracle-mcp/server.mjs`
  - `opennox-re.json` → `<OpenNox>/tools/nox-re-mcp/server.mjs`
  - `opennox-playtest.json` → `<OpenNox>/tools/opennox-playtest-mcp/server.mjs`

## Sources and licenses

| Bundled material | Pinned source | License |
|---|---|---|
| Curated engineering skills (17), game-dev subagents (16), and forked zero-dependency memory MCP (`mcp/memory/`) | [ECC / ecc-universal v2.2.3](https://github.com/affaan-m/ECC) | [MIT](licenses/ecc-MIT.txt) |
| Three engine-agnostic skills (`ai-behavior-trees-utility-ai`, `performance-optimization`, `save-systems`) | [Awesome Gamedev Agent Skills v2.0.0](https://github.com/gamedev-skills/awesome-gamedev-agent-skills/tree/2ee85183666929223cc8b1bdb53da5e7d3fb4804) | [Apache-2.0](licenses/awesome-gamedev-LICENSE.txt), [notice](licenses/awesome-gamedev-NOTICE.txt) |
| All 26 official skills shipped with PixiJS 8.22.0 (frontmatter descriptions condensed for context budget) | [PixiJS v8.22.0 skill source](https://github.com/pixijs/pixijs/tree/5b41ee37fd36c61e089113345a8f12cf1c3323cf/skills) | [MIT](licenses/pixijs-MIT.txt) |
| OpenAI Game Studio's web architecture, playtest, and UI skills (`web-game-foundations`, `game-playtest`, `game-ui-frontend`) | [OpenAI Game Studio source](https://github.com/openai/plugins/tree/981b02c0c44058b595f3b4180002c3ae3c806d40/plugins/game-studio) | [MIT](licenses/openai-game-studio-MIT.txt), as declared in the upstream plugin manifest |
| Architecture review adaptation and profiling report ideas (`game-architecture-review`) | [Claude Code Game Studios source](https://github.com/Donchitos/Claude-Code-Game-Studios/tree/abc0de79d6ceb0b5d7aa693945849b3937afbe6a/.claude/skills) | [MIT](licenses/claude-code-game-studios-MIT.txt) |
| Original shared & engine workflows, `rules/ssd-storage-conservation.md`, MCP templates, and installer | This repository | [MIT](LICENSE) |
