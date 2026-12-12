# AI Game Dev Skills

A portable AI coding agent skill collection for game architecture, AI, saves, playtesting, and renderer performance. It includes engine-specific workflows for OpenArcanum and SBGame.

## Install

Clone the repository to a stable directory on each PC. From the clone, run the installer with Python 3.9 or newer.

```sh
python3 install.py
```

The installer links each skill into `~/.agents/skills`, the user-level agent skill directory. A later `git pull` updates the linked skills. Rerun the installer when an update adds skill folders, or pass `--replace-symlinks` after moving the clone. Keep the clone in place while the links are installed. On Windows, use `py -3 install.py` with permission to create directory symlinks.

Use `--profile openarcanum` for the shared skills and the official PixiJS pack, or `--profile sbgame` for the shared skills and the SBGame profiler. Run with `--dest /path/to/project/.agents/skills` for project-scoped discovery (recommended when a workspace should prioritize its profile over global skill context budgets). The installer preserves existing entries and reports name conflicts before creating links.

## Skill map

| Task | Skills |
|---|---|
| Find a frame-time bottleneck | `performance-optimization` |
| Diagnose or compare renderer performance in SBGame | `sbgame-renderer-profiling` |
| Work on OpenArcanum’s PixiJS renderer | `pixijs`, `pixijs-performance`, `pixijs-scene-core-concepts` |
| Design AI selection or persistence | `ai-behavior-trees-utility-ai`, `save-systems` |
| Review architecture or playtest a browser game | `game-architecture-review`, `web-game-foundations`, `game-playtest`, `game-ui-frontend` |

Open the relevant game checkout when using an engine-specific skill. The SBGame skill uses that checkout’s existing runner, asset validation, CPU analyzer, and qualification thresholds. Robert Nystrom’s *Game Programming Patterns* is a reference for game loops, event queues, data locality, dirty flags, and spatial partitioning. [Book contents](https://gameprogrammingpatterns.com/contents.html)

## Sources and licenses

| Bundled material | Pinned source | License |
|---|---|---|
| Three engine-agnostic skills | [Awesome Gamedev Agent Skills v2.0.0](https://github.com/gamedev-skills/awesome-gamedev-agent-skills/tree/2ee85183666929223cc8b1bdb53da5e7d3fb4804) | [Apache-2.0](licenses/awesome-gamedev-LICENSE.txt), [notice](licenses/awesome-gamedev-NOTICE.txt) |
| All 26 official skills shipped with PixiJS 8.22.0 | [PixiJS v8.22.0 skill source](https://github.com/pixijs/pixijs/tree/5b41ee37fd36c61e089113345a8f12cf1c3323cf/skills) | [MIT](licenses/pixijs-MIT.txt) |
| OpenAI Game Studio’s web architecture, playtest, and UI skills | [OpenAI Game Studio source](https://github.com/openai/plugins/tree/981b02c0c44058b595f3b4180002c3ae3c806d40/plugins/game-studio) | [MIT](licenses/openai-game-studio-MIT.txt), as declared in the upstream plugin manifest |
| Architecture review adaptation and profiling report ideas | [Claude Code Game Studios source](https://github.com/Donchitos/Claude-Code-Game-Studios/tree/abc0de79d6ceb0b5d7aa693945849b3937afbe6a/.claude/skills) | [MIT](licenses/claude-code-game-studios-MIT.txt) |

The three OpenAI skills keep their upstream instructions with reference paths adjusted for standalone installation. The architecture review skill uses the upstream traceability approach. The SBGame workflow also draws on the studio’s `perf-profile` reporting approach and uses the actual SBGame runner for measurement. The installer and original material are covered by the [repository license](LICENSE).
