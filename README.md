# AI Game Dev Skills

A portable Antigravity skill and rule collection for game architecture, AI, save systems, playtesting, renderer performance, SSD wearout/storage conservation, binary/engine parity reimplementation, and isolated release validation. It includes shared engine-agnostic skills and an always-on storage conservation rule alongside project profiles for **OpenArcanum**, **SBGame**, **OpenNox**, **Uniginex (HeavenBench)**, and **TES3MP (MWNet)**.

## Install in Antigravity

Clone the repository to a stable directory on each PC (for example `~/dev/ai-game-dev-skills`) and run `install.py` with Python 3.9 or newer.

### Recommended setup (workspace-sandbox & context-budget friendly)

Link the 11 shared engine-agnostic skills globally into `~/.agents/skills`, sync the always-on SSD wearout & storage conservation rule into your global agent instructions, and install each project's profile into `<project>/.agents/skills` using `--copy`. Real workspace skill directories receive highest discovery priority in Antigravity (never evicted by global skill context-budget limits) and remain readable inside workspace-sandboxed tool runners that cannot traverse symlinks escaping the repository root:

```sh
# 1. Global shared game-dev skills (~/.agents/skills) + global SSD storage policy rule
python3 install.py --profile core --skip-existing \
  --install-rule ~/.gemini/config/plugins/codex-import/rules/codex.md \
  --install-rule ~/.codex/AGENTS.md

# 2. Per-workspace profiles (real copies for full Antigravity discovery & sandbox readability)
python3 install.py --profile opennox     --dest /path/to/opennox/.agents/skills     --copy --overwrite
python3 install.py --profile uniginex    --dest /path/to/uniginex/.agents/skills    --copy --skip-existing --git-exclude
python3 install.py --profile tes3mp      --dest /path/to/TES3MP/.agents/skills      --copy --skip-existing --git-exclude
python3 install.py --profile openarcanum --dest /path/to/openarcanum/.agents/skills --copy --overwrite
python3 install.py --profile sbgame      --dest /path/to/sbgame/.agents/skills      --copy --skip-existing --git-exclude
```

- Pass `--copy` when installing into `<project>/.agents/skills` so workspace containment and terminal sandboxes can read `SKILL.md` and `references/*` without leaving the project root (`--overwrite` refreshes previously copied skills).
- Pass `--git-exclude` when installing untracked skills into a Git checkout so their paths are added to `<project>/.git/info/exclude` without touching tracked `.gitignore` files (omit `--git-exclude` when committing `.agents/skills` directly into the project repo).
- Pass `--engine-only` when installing into `<project>/.agents/skills` if you want only that project's engine-specific skills in the workspace folder while relying on `~/.agents/skills` for `core`.
- Pass `--replace-symlinks` after moving the clone to update existing symlinks in `~/.agents/skills`.
- Pass `--install-rule <file>` (repeatable) to create or update the `<!-- storage-policy:start/end -->` SSD wearout & space conservation rule block inside global or workspace agent instruction files (`~/.gemini/config/plugins/codex-import/rules/codex.md`, `~/.codex/AGENTS.md`, `CLAUDE.md`).
- **Antigravity Plugin alternative:** The repository root also ships a valid `plugin.json` and `rules/ssd-storage-conservation.md`, so cloning or symlinking the repo to `~/.gemini/config/plugins/ai-game-dev-skills` exposes all 50 skills plus the always-on SSD storage rule as a single toggleable plugin in Antigravity Customizations (`customization://ai-game-dev-skills`).

On Windows, run `py -3 install.py` (use `--copy` if Developer Mode or symlink permissions are disabled).

## Profiles and skill map

| Profile | Included skills | Purpose |
|---|---|---|
| `core` | `ai-behavior-trees-utility-ai`, `electron-game-runtime`, `game-architecture-review`, `game-playtest`, `game-ui-frontend`, `performance-optimization`, `save-systems`, `ssd-storage-conservation`, `typescript-realtime-performance`, `web-game-foundations`, `webgpu-webgl-vulkan-optimization` | Shared engine-agnostic architecture, Electron runtime tuning, WebGPU/WebGL2/Vulkan & TypeScript V8 performance, SSD wearout/TBW & Btrfs reflink storage conservation, AI decision design, persistence, UI, and browser playtesting |
| `openarcanum` | `core` + `arcanum-oracle-audit`, `openarcanum-smoke-verify`, and 26 `pixijs*` skills (`pixijs`, `pixijs-performance`, `pixijs-scene-core-concepts`, ...) | OpenArcanum Arcanum 1.0.7.4 Ghidra 12.1.4 + Wine 11.0 800×600 Oracle parity audit, `local-tmp` V8/prlimit memory-capped test isolation, 3-lane MicroProfiler, clean-profile AppImage qualification, and PixiJS v8 renderer workflows |
| `sbgame` | `core` + `sbgame-microprofiler`, `sbgame-playtest`, `sbgame-reimplementation`, `sbgame-renderer-profiling` | SBGame original PC 1.01 3-tier parity (RE docs, Ghidra 12.1.2, isolated Wine 11.13 oracle), 8-lane MicroProfiler, 1–6 player rootless Docker/desktop playtesting, and Babylon.js WebGPU/WebGL2 renderer qualification |
| `opennox` | `core` + `nox-reimplementation`, `opennox-microprofiler`, `opennox-smoke-verify`, `opennox-renderer-diagnostics`, `opennox-release-qualification` | Original Nox 3-tier parity verification (`old/`, project-local Ghidra, isolated `Xephyr`+Wine), multi-lane `@dev-zetta/microprofiler` profiling, `temp/`-isolated smokes & Btrfs storage checks, PixiJS/Babylon 3D GPU matrix & cadence diagnostics, and paired `.noxsave` campaign/UDP/GPLv3 release qualification |
| `uniginex` | `core` + `heavenbench-verify` | HeavenBench Filament `.mat` regeneration, CTest contract checks, serial Vulkan/OpenGL GPU smoke, 105 visual audit scenes, and tour profiling |
| `tes3mp` | `core` + `mwnet-release-validation` | TES3MP / MWNet disk-backed scratch (`CI/with_disk_tmp.sh`), isolated Docker rendered gameplay, WAL/snapshot recovery, 16-peer/outage gates, and immutable release verdicts |
| `all` | All 50 bundled skills | Full collection |

Open the relevant game checkout when using an engine-specific skill. Each workflow delegates to that checkout's pinned runners, temp-storage wrappers, asset digests, and qualification thresholds without hardcoding machine paths. Robert Nystrom's *Game Programming Patterns* is a reference for game loops, event queues, data locality, dirty flags, and spatial partitioning. [Book contents](https://gameprogrammingpatterns.com/contents.html)

## Sources and licenses

| Bundled material | Pinned source | License |
|---|---|---|
| Three engine-agnostic skills (`ai-behavior-trees-utility-ai`, `performance-optimization`, `save-systems`) | [Awesome Gamedev Agent Skills v2.0.0](https://github.com/gamedev-skills/awesome-gamedev-agent-skills/tree/2ee85183666929223cc8b1bdb53da5e7d3fb4804) | [Apache-2.0](licenses/awesome-gamedev-LICENSE.txt), [notice](licenses/awesome-gamedev-NOTICE.txt) |
| All 26 official skills shipped with PixiJS 8.22.0 | [PixiJS v8.22.0 skill source](https://github.com/pixijs/pixijs/tree/5b41ee37fd36c61e089113345a8f12cf1c3323cf/skills) | [MIT](licenses/pixijs-MIT.txt) |
| OpenAI Game Studio's web architecture, playtest, and UI skills (`web-game-foundations`, `game-playtest`, `game-ui-frontend`) | [OpenAI Game Studio source](https://github.com/openai/plugins/tree/981b02c0c44058b595f3b4180002c3ae3c806d40/plugins/game-studio) | [MIT](licenses/openai-game-studio-MIT.txt), as declared in the upstream plugin manifest |
| Architecture review adaptation and profiling report ideas (`game-architecture-review`) | [Claude Code Game Studios source](https://github.com/Donchitos/Claude-Code-Game-Studios/tree/abc0de79d6ceb0b5d7aa693945849b3937afbe6a/.claude/skills) | [MIT](licenses/claude-code-game-studios-MIT.txt) |
| Original shared & engine workflows (`electron-game-runtime`, `ssd-storage-conservation`, `webgpu-webgl-vulkan-optimization`, `typescript-realtime-performance`, `arcanum-oracle-audit`, `openarcanum-smoke-verify`, `sbgame-microprofiler`, `sbgame-playtest`, `sbgame-reimplementation`, `sbgame-renderer-profiling`, `nox-reimplementation`, `opennox-microprofiler`, `opennox-smoke-verify`, `opennox-renderer-diagnostics`, `opennox-release-qualification`, `heavenbench-verify`, `mwnet-release-validation`), `rules/ssd-storage-conservation.md`, and installer | This repository | [MIT](LICENSE) |
