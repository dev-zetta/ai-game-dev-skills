# Codex installation

Introduced in v2.3.0, this mode installs this repository's bundled skills and local
MCP servers for Codex. It uses copied files, a validated TOML configuration block, an ownership
manifest, and reversible transactions. The implementation uses Python's standard
library; no `pip`, `npm install`, or downloaded launcher is needed.

## Requirements and current conventions

Requirements:

- Python **3.11+** for `tomllib` validation. Existing non-Codex modes retain their
  Python 3.10+ implementation.
- Node **18+** to run the bundled MCP servers. A supported Node LTS is preferable.
- `clangd` to use semantic C/C++ tools. Registration, previews, memory tools, and
  the isolated protocol tests do not require a native clangd installation.
- A local Codex client. Named configuration profiles require **Codex 0.134.0+**.

Conventions were checked against current OpenAI documentation on **2026-12-16**
and the available Codex CLI **0.172.0-alpha.2**:

| Item | Location or behavior |
| --- | --- |
| User skills | `~/.agents/skills/<skill>/SKILL.md` |
| Project skills | `<project>/.agents/skills/<skill>/SKILL.md` |
| User configuration | `$CODEX_HOME/config.toml`; `CODEX_HOME` defaults to `~/.codex` |
| Named configuration profile | `$CODEX_HOME/<name>.config.toml` |
| Project configuration | `<project>/.codex/config.toml`, loaded only for a trusted project |
| MCP registration | `[mcp_servers.<name>]` with `command`, `args`, optional `cwd`, `env_vars`, and `env` |

References: [skills and discovery](https://learn.chatgpt.com/docs/build-skills),
[MCP configuration](https://learn.chatgpt.com/docs/extend/mcp?surface=cli),
[profiles and CODEX_HOME](https://learn.chatgpt.com/docs/config-file/config-advanced),
and [configuration precedence](https://learn.chatgpt.com/docs/config-file/config-basic).

Codex 0.134.0+ no longer selects profiles from `[profiles.<name>]` in the base
configuration. This installer writes the current separate-file format. It leaves
any legacy tables unchanged. User and project installation scopes do not depend
on named profile support.

## CachyOS / Arch setup

If the prerequisites are missing, install them through the system package
manager. These commands are preparation steps for you to run; the installer
never runs a package manager or escalates privileges.

```sh
sudo pacman -Syu --needed python nodejs clang
python3 --version
node --version
clangd --version
codex --version
```

On Arch, the **`clang`** package supplies `/usr/bin/clangd`; a separate package
named `clangd` is unnecessary. See the [official package file
list](https://archlinux.org/packages/extra/x86_64/clang/files/) and
[CachyOS package-management guidance](https://wiki.cachyos.org/configuration/post_install_setup/).
If Node is already managed with a version manager, use that existing installation
and ensure the Codex process can find it.

For a CMake project using Ninja or Makefiles, generate its compilation database:

```sh
cmake -S /path/to/project -B /path/to/project/build -DCMAKE_EXPORT_COMPILE_COMMANDS=ON
```

Use the project's normal preset and other configure options. The clangd bridge
checks common build directories, including `build`, `build-debug`,
`build-release`, and `build-mwnet-release`. For another layout, forward
`CLANGD_COMPILE_COMMANDS_DIR` or supply `compileCommandsDir` to a C++ MCP tool.

## Choose an installation scope

### User scope: shared core tools

From a checkout containing the patch:

```sh
python3 install.py --install-codex --profile core --dry-run
python3 install.py --install-codex --profile core
codex mcp list
```

This installs 29 core skills plus `game-dev-memory` and `cpp-clangd`. User-scope
servers use the working directory supplied by Codex. The memory server finds the
nearest Git project and uses its `.ecc/memory` directory by default. The clangd
server discovers the project from the tool's arguments, environment overrides,
or working directory.

The installer does not run either server. Memory files and clangd indexes are
runtime data, created only when the corresponding tools need them.

### Project scope: keep project tooling together

```sh
python3 install.py --install-codex \
  --codex-project /path/to/TES3MP --profile tes3mp --dry-run

python3 install.py --install-codex \
  --codex-project /path/to/TES3MP --profile tes3mp
```

Project scope puts skills under the project's `.agents/skills`, runtime copies
and installer state under `.codex`, and registrations in `.codex/config.toml`.
It sets the MCP working directory to the project root. The project directory must
already exist. Trust the project through Codex's normal workflow when you are
ready to use its configuration; the installer does not edit trust decisions.

If the shared core skills are already installed for your user, add
`--engine-only` to install only the project's additional skills. This avoids
duplicate discovered skills. Both MCP registrations still appear in the project
configuration and take precedence over user registrations with the same names.

All existing skill selections work: `all`, `core`, `openarcanum`, `sbgame`,
`opennox`, `uniginex`, and `tes3mp`. The default remains `all`; use `core`
explicitly for the smaller shared set. `--no-ecc` removes the curated ECC skills;
`--engine-only` keeps project-specific skills. With `--profile core`,
`--engine-only` retains the core selection, matching the existing installer.

### Named Codex configuration profiles

```sh
python3 install.py --install-codex --profile core \
  --codex-profile game-dev --dry-run

python3 install.py --install-codex --profile core \
  --codex-profile game-dev

codex --profile game-dev mcp list
codex --profile game-dev
```

Inside Codex, `/mcp` shows active servers and `/skills` shows discovered skills.
The global-flag form `codex --profile NAME mcp list --json` was also checked with
CLI 0.172.0-alpha.2 in an isolated configuration directory.

`--profile` and `--codex-profile` have separate meanings:

| Flag | Meaning |
| --- | --- |
| `--profile tes3mp` | Select this repository's core + TES3MP/MWNet skills |
| `--codex-profile game-dev` | Put MCP registrations in `game-dev.config.toml`, activated by `codex --profile game-dev` |

A named profile is a configuration layer, not a separate Codex home. Its skills
are still discovered from the normal skill directories, including when another
profile is active. The installer does not disable other skills or rewrite
`[[skills.config]]` settings. Profiles do not implicitly isolate memory data.

One installation scope owns each copied skill directory. Installing another
scope over an already owned skill name is rejected. Prefer one shared core
installation plus project-scoped engine skills, or choose separate, nonoverlapping
selections. `--dest` can redirect copies, but Codex only discovers them if that
destination is a supported skill location. `--codex-project` and
`--codex-profile` cannot be combined.

## Optional project MCPs

The same repository-root options supported by Antigravity work in Codex mode:

```sh
python3 install.py --install-codex --profile openarcanum \
  --codex-project /path/to/OpenArcanum \
  --openarcanum-root /path/to/OpenArcanum --dry-run
```

| Option | Registered server | Required file relative to the supplied checkout |
| --- | --- | --- |
| `--openarcanum-root DIR` | `openarcanum-oracle` (plus `openarcanum-playtest` if present) | `scripts/oracle/oracle-mcp-server.mts` (`scripts/playtest/playtest-mcp-server.mts` optional) |
| `--sbgame-root DIR` | `sbgame-oracle` | `tools/oracle-mcp/server.mjs` |
| `--opennox-root DIR` | `opennox-re` (plus `opennox-playtest` if present) | `tools/nox-re-mcp/server.mjs` (`tools/opennox-playtest-mcp/server.mjs` optional) |

Each file is validated before any installation writes. These external project
servers are referenced in their own checkouts, not copied into the bundled
runtime. Their dependencies and Node version requirements belong to those
projects. In particular, do not assume the bundled servers' Node 18 minimum is
sufficient for a `.mts` entry point.

`--no-clangd` omits `cpp-clangd`. Repeating an existing installation with that
flag removes only the owned clangd registration and copied clangd payload. The
memory registration remains. Repeat all desired optional root flags on updates;
omitting one removes that scope's previously managed optional registration.

## Preservation, updates, and conflicts

The installer constructs and validates the whole plan before making changes.
`--dry-run` prints proposed file operations and returns without creating output
directories, lock files, backups, manifests, or bytecode in this checkout. It
does not launch Node, clangd, Codex, or any package manager.

The Codex TOML edit is limited to a clearly marked installer-owned block.
Existing model settings, provider definitions, sandbox settings, trust entries,
other MCP servers, comments, and formatting outside that block are retained.
The complete result is parsed with `tomllib` before writing. There is no
whole-file TOML reserialization.

A TOML layout that cannot be safely extended is rejected before writing. For
example, a sealed inline `mcp_servers = { ... }` table cannot accept the new
server tables. Convert that layout to ordinary `[mcp_servers.<name>]` tables
deliberately before installing. Existing HTTP registrations with the same names
in the inherited user config are also rejected to avoid mixing transports.

The installer refuses an unmanaged `game-dev-memory`, `cpp-clangd`, or requested
optional-server name collision. It also refuses an existing skill directory
that it does not own, even if its name matches a bundled skill. It does not
silently adopt or overwrite existing installations. Review the conflicting
entry and either keep it, move it yourself, or choose another scope/selection.

Managed copied files are tracked by content hash. Updates change only differing
files and prune only files previously owned by that installation. Unrelated
skills and files remain intact. An unchanged rerun creates no new revision and
leaves file modification times unchanged. A change in the selected skill profile
is an update to that scope, including removal of its no-longer-selected skills.

Edits to managed files or the managed TOML block cause a conflict rather than
being discarded. Keep local modifications separately and resolve the conflict
before updating. Symlinked output paths are rejected rather than followed into
an unexpected location. Do not edit the ownership manifest to bypass a conflict.

Codex layers configuration: project settings override a selected named profile,
which overrides user settings. Other layers and administrator policy can still
affect the effective servers. This installer only owns the selected config file;
it does not rewrite other layers to force its settings to win.
For example, an inherited `enabled = false` is preserved; registration alone
does not override a server-disable policy.

The legacy `--overwrite`, `--replace-symlinks`, `--skip-existing`, `--git-exclude`,
and `--install-rule` flags are rejected in Codex mode, so they cannot perform
untracked writes alongside a transaction. `--copy` is accepted but redundant.
The old standalone skill and Antigravity modes retain those existing options.
`--dry-run` and `--rollback` are Codex-only and fail before any legacy-mode writes.

Codex mode installs the requested skills and MCPs. It does not translate
Antigravity's subagent definitions into Codex roles or install an always-on
storage rule. The storage-conservation skill is included in the normal core set.

## Rollback

Every changed installation prints a revision ID. Rollback operates in reverse
installation order; a no-op rerun does not add another revision.

```sh
# User scope: inspect, then undo the latest applied transaction.
python3 install.py --install-codex --rollback --dry-run
python3 install.py --install-codex --rollback

# Project scope: use the same project selector as the install.
python3 install.py --install-codex --codex-project /path/to/TES3MP \
  --rollback --dry-run

# Named profile: use the same profile selector.
python3 install.py --install-codex --codex-profile game-dev \
  --rollback REVISION_ID --dry-run
```

Rollback restores the previous owned files and configuration block and removes
files created by that revision. It retains unrelated configuration changes made
after installation when they can be separated safely from the managed block.
If an affected owned output changed after the transaction, rollback refuses the
whole operation before applying it. An explicit revision must be the latest applied
revision for that scope; it cannot skip later updates.

File writes use atomic replacement. A caught application error triggers an undo
of completed operations. This is a local filesystem transaction, not a guarantee
against power loss or a killed process midway through a multi-file update.
Keep the installer state and backups until you no longer need rollback. Backup
files can include original configuration content and are stored with restrictive
permissions; they should not be committed or synchronized as public project data.

Installer state lives in these directories:

| Scope | State and copied runtime |
| --- | --- |
| User | `$CODEX_HOME/ai-game-dev-skills/default/` |
| Named profile | `$CODEX_HOME/ai-game-dev-skills/profile-NAME/` |
| Project | `<project>/.codex/ai-game-dev-skills/default/` |

Each directory contains `bundle/`, `manifest.json`, and private
`backups/<revision>.json` journals. One `.installer.lock` in the parent
`ai-game-dev-skills/` directory prevents concurrent transactions in that scope.

After a killed process or power loss, the lock may remain. Confirm that the PID
recorded in that lock is no longer an installer process before removing only
that stale lock file. Preserve the manifest, bundle, and journals. Then preview
`--rollback --dry-run` using the same scope options and run the rollback to
recover the pending transaction. Do not remove a lock held by a running
installer. Ambiguous changes are refused for manual review rather than guessed.

## Multi-PC portability

Run the same installer and skill selection on each PC. The two bundled MCP
servers and selected skills are copied, so moving or removing the source checkout
after installation does not break their installed copies. The default executable
is `node` on Codex's `PATH`; neither `npx` nor a global npm package is involved.
The runtime has its own `package.json` declaring CommonJS for memory-library
`.js` files, so it also works inside projects whose outer package uses
`"type": "module"`. Both MCP entry points remain `.mjs` modules.

Configuration arguments use absolute paths generated for that machine. Do not
copy a rendered config or rollback state to a different username or filesystem
layout. Copy the source/patch and repeat the install there. For a moved installed
project, roll back at the old location before moving it, then install at the new
location; do not assume historical absolute paths have moved with the directory.

For a desktop-launched Codex process with a different `PATH`, choose explicit
executables during installation:

```sh
python3 install.py --install-codex --profile core \
  --node-command /usr/bin/node --clangd-bin /usr/bin/clangd --dry-run
```

These are executable values, not shell snippets. Paths with spaces are passed as
single arguments and TOML strings are escaped. Path-valued executable options
expand a leading `~` and resolve relative paths at install time. Bare executable
names use Codex's runtime `PATH`. No shell executes these values, and the
installer does not interpolate `$VARIABLE` or shell substitutions.

The configuration forwards only these relevant optional environment overrides:

| Variable | Server | Purpose |
| --- | --- | --- |
| `CLANGD_BIN` | `cpp-clangd` | Native clangd executable; an explicit `--clangd-bin` takes precedence |
| `CLANGD_PROJECT_ROOT` | `cpp-clangd` | C++ project-root override |
| `CLANGD_COMPILE_COMMANDS_DIR` | `cpp-clangd` | Directory containing `compile_commands.json` |
| `ECC_MEMORY_PROJECT_ROOT` | `game-dev-memory` | Project/team vault base; the server adds `project` and `team` subdirectories |
| `ECC_MEMORY_USER_ROOT` | `game-dev-memory` | User vault location when user scope is enabled |
| `ECC_MEMORY_ALLOW_USER_SCOPE` | `game-dev-memory` | Set to `1` only when user-scope memory access is wanted |

`ECC_MEMORY_HARNESS` is set explicitly to `codex`. Existing memory vault content
is not migrated, reset, or included in installer rollback. The installer does
not create memory records or enable user-scope access by default.

## Isolated verification

Run the automated suite from the repository root:

```sh
python3 -B -m unittest discover -s tests -v
```

The tests use temporary homes, explicit Codex directories, and disposable
projects. They cover configuration preservation, profile selection, dry-run
purity, repeat updates, conflicts, rollback, failure recovery, paths with spaces,
and existing Antigravity behavior. Node-based smoke tests initialize the copied
MCP servers and exercise their protocol and isolated memory operations; they are
skipped when Node is unavailable. The suite does not require network access,
Codex login, or a native clangd installation.
When a compatible Codex CLI is available, additional tests ask it to parse the
generated user and named-profile files with `mcp list --json`. They do not start
a model session or register servers in a live configuration. Node smoke tests
also skip on Node versions below 18; current-profile CLI tests skip below 0.134.0.

For a manual preview with no live destinations, choose a disposable path:

```sh
python3 install.py --install-codex --profile core \
  --codex-home /tmp/game-dev-codex-review/config \
  --dest /tmp/game-dev-codex-review/skills \
  --dry-run
```

Both overrides matter: setting `CODEX_HOME` alone does not redirect
`~/.agents/skills`. The `--dest` path in this example is for inspection and tests;
it is not a normal Codex skill-discovery directory.

After a real installation, check `codex mcp list`, or the profile form shown
above, and then `/mcp` in a new Codex session. In a trusted project, request
`cpp_status` with that project's root, then a symbol or hover query against a
known source file. Native clangd semantic correctness must be verified on a
machine with the project's actual toolchain and compilation database.
