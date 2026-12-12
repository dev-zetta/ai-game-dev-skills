# AI Game Dev Skills

A portable Antigravity skill collection for game architecture, AI, save systems, playtesting, renderer performance, binary/engine parity reimplementation, and isolated release validation. It includes shared engine-agnostic skills alongside project profiles for **OpenArcanum**, **SBGame**, **OpenNox**, **Uniginex (HeavenBench)**, and **TES3MP (MWNet)**.

## Install in Antigravity

Clone the repository to a stable directory on each PC (for example `~/dev/ai-game-dev-skills`) and run `install.py` with Python 3.9 or newer.

### Recommended setup (context-budget friendly)

Link the 10 shared engine-agnostic skills globally into `~/.agents/skills`, and link each project's profile directly into `<project>/.agents/skills`. Workspace-level `.agents/skills` receive highest discovery priority in Antigravity (never evicted by global skill context-budget limits) while keeping engine-specific packs (such as the 26 PixiJS skills) out of unrelated C++ or Vulkan workspaces:

```sh
# 1. Global shared game-dev skills (~/.agents/skills)
python3 install.py --profile core

# 2. Per-workspace profiles (highest priority in Antigravity, clean git status)
python3 install.py --profile opennox     --dest /path/to/opennox/.agents/skills     --skip-existing --git-exclude
python3 install.py --profile uniginex    --dest /path/to/uniginex/.agents/skills    --skip-existing --git-exclude
python3 install.py --profile tes3mp      --dest /path/to/TES3MP/.agents/skills      --skip-existing --git-exclude
python3 install.py --profile openarcanum --dest /path/to/openarcanum/.agents/skills --skip-existing --git-exclude
python3 install.py --profile sbgame      --dest /path/to/sbgame/.agents/skills      --skip-existing --git-exclude
```

- Pass `--git-exclude` when linking into a Git checkout so linked skill paths are added to `<project>/.git/info/exclude` without touching tracked `.gitignore` files.
- Pass `--engine-only` when linking into `<project>/.agents/skills` if you want only that project's engine-specific skills in the workspace folder while relying on `~/.agents/skills` for `core`.
- Pass `--replace-symlinks` after moving the clone to update existing symlinks.
- **Antigravity Plugin alternative:** The repository root also ships a valid `plugin.json`, so cloning or symlinking the repo to `~/.gemini/config/plugins/ai-game-dev-skills` exposes all 41 skills as a single toggleable plugin in Antigravity Customizations (`customization://ai-game-dev-skills`).

A later `git pull` updates all linked skills in place. On Windows, run `py -3 install.py` with Developer Mode or symlink permissions enabled.

## Profiles and skill map

| Profile | Included skills | Purpose |
|---|---|---|
| `core` | `ai-behavior-trees-utility-ai`, `electron-game-runtime`, `game-architecture-review`, `game-playtest`, `game-ui-frontend`, `performance-optimization`, `save-systems`, `typescript-realtime-performance`, `web-game-foundations`, `webgpu-webgl-vulkan-optimization` | Shared engine-agnostic architecture, Electron runtime tuning, WebGPU/WebGL2/Vulkan & TypeScript V8 performance, AI decision design, persistence, UI, and browser playtesting |
| `openarcanum` | `core` + 26 `pixijs*` skills (`pixijs`, `pixijs-performance`, `pixijs-scene-core-concepts`, ...) | OpenArcanum Electron/TypeScript/PixiJS v8 renderer, scene graph, shaders/filters, assets, and migration |
| `sbgame` | `core` + `sbgame-renderer-profiling` | SBGame Electron renderer profiling and qualification on Babylon.js WebGPU and WebGL2 |
| `opennox` | `core` + `nox-reimplementation`, `opennox-smoke-verify` | Original Nox 3-tier parity verification (`old/`, project-local Ghidra, isolated `Xephyr`+Wine) and `temp/`-isolated campaign/UDP/Electron smokes |
| `uniginex` | `core` + `heavenbench-verify` | HeavenBench Filament `.mat` regeneration, CTest contract checks, serial Vulkan/OpenGL GPU smoke, 105 visual audit scenes, and tour profiling |
| `tes3mp` | `core` + `mwnet-release-validation` | TES3MP / MWNet disk-backed scratch (`CI/with_disk_tmp.sh`), isolated Docker rendered gameplay, WAL/snapshot recovery, 16-peer/outage gates, and immutable release verdicts |
| `all` | All 41 bundled skills | Full collection |

Open the relevant game checkout when using an engine-specific skill. Each workflow delegates to that checkout's pinned runners, temp-storage wrappers, asset digests, and qualification thresholds without hardcoding machine paths. Robert Nystrom's *Game Programming Patterns* is a reference for game loops, event queues, data locality, dirty flags, and spatial partitioning. [Book contents](https://gameprogrammingpatterns.com/contents.html)

## Sources and licenses

| Bundled material | Pinned source | License |
|---|---|---|
| Three engine-agnostic skills (`ai-behavior-trees-utility-ai`, `performance-optimization`, `save-systems`) | [Awesome Gamedev Agent Skills v2.0.0](https://github.com/gamedev-skills/awesome-gamedev-agent-skills/tree/2ee85183666929223cc8b1bdb53da5e7d3fb4804) | [Apache-2.0](licenses/awesome-gamedev-LICENSE.txt), [notice](licenses/awesome-gamedev-NOTICE.txt) |
| All 26 official skills shipped with PixiJS 8.22.0 | [PixiJS v8.22.0 skill source](https://github.com/pixijs/pixijs/tree/5b41ee37fd36c61e089113345a8f12cf1c3323cf/skills) | [MIT](licenses/pixijs-MIT.txt) |
| OpenAI Game Studio's web architecture, playtest, and UI skills (`web-game-foundations`, `game-playtest`, `game-ui-frontend`) | [OpenAI Game Studio source](https://github.com/openai/plugins/tree/981b02c0c44058b595f3b4180002c3ae3c806d40/plugins/game-studio) | [MIT](licenses/openai-game-studio-MIT.txt), as declared in the upstream plugin manifest |
| Architecture review adaptation and profiling report ideas (`game-architecture-review`) | [Claude Code Game Studios source](https://github.com/Donchitos/Claude-Code-Game-Studios/tree/abc0de79d6ceb0b5d7aa693945849b3937afbe6a/.claude/skills) | [MIT](licenses/claude-code-game-studios-MIT.txt) |
| Original shared & engine workflows (`electron-game-runtime`, `webgpu-webgl-vulkan-optimization`, `typescript-realtime-performance`, `sbgame-renderer-profiling`, `nox-reimplementation`, `opennox-smoke-verify`, `heavenbench-verify`, `mwnet-release-validation`) and installer | This repository | [MIT](LICENSE) |
