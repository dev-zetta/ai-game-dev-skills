"""Link, copy, or package bundled game-dev & curated ECC skills, agents, rules, and MCPs."""

import argparse
import json
import os
import re
import shutil
import sys
from pathlib import Path


REPO = Path(__file__).resolve().parent

GAME_CORE_SKILLS = frozenset({
    "ai-behavior-trees-utility-ai",
    "cpp-fuzzing-sanitizers",
    "electron-game-runtime",
    "game-architecture-review",
    "game-playtest",
    "game-ui-frontend",
    "performance-optimization",
    "save-systems",
    "ssd-storage-conservation",
    "typescript-realtime-performance",
    "web-game-foundations",
    "webgpu-webgl-vulkan-optimization",
})

ECC_CORE_SKILLS = frozenset({
    "agent-introspection-debugging",
    "architecture-decision-records",
    "conventional-commit-review",
    "council",
    "cpp-coding-standards",
    "cpp-testing",
    "docker-patterns",
    "e2e-testing",
    "error-handling",
    "iterative-retrieval",
    "production-audit",
    "security-review",
    "strategic-compact",
    "tdd-workflow",
    "unified-memory",
    "verification-loop",
    "vue-patterns",
})

CORE_SKILLS = GAME_CORE_SKILLS | ECC_CORE_SKILLS

OPENARCANUM_SKILLS = frozenset({
    "arcanum-oracle-audit",
    "openarcanum-playtest-perfetto",
    "openarcanum-smoke-verify",
})

SBGAME_SKILLS = frozenset({
    "sbgame-microprofiler",
    "sbgame-playtest",
    "sbgame-reimplementation",
    "sbgame-renderer-profiling",
})

OPENNOX_SKILLS = frozenset({
    "nox-reimplementation",
    "opennox-live-playtest",
    "opennox-microprofiler",
    "opennox-smoke-verify",
    "opennox-renderer-diagnostics",
    "opennox-release-qualification",
})

TES3MP_SKILLS = frozenset({
    "mwnet-release-validation",
    "mwnet-lua-sol2-api",
    "mwnet-net-protocol-sync",
})

ENGINE_PROFILES: dict[str, callable] = {
    "core": lambda name: False,
    "openarcanum": lambda name: name.startswith("pixijs") or name in OPENARCANUM_SKILLS,
    "sbgame": lambda name: name in SBGAME_SKILLS,
    "opennox": lambda name: name in OPENNOX_SKILLS,
    "uniginex": lambda name: name == "heavenbench-verify",
    "tes3mp": lambda name: name in TES3MP_SKILLS,
}

PROFILES = ("all", "core", "openarcanum", "sbgame", "opennox", "uniginex", "tes3mp")


def write_if_changed(target: Path, content: str) -> bool:
    """Write UTF-8 text only when content differs, avoiding unnecessary SSD writes."""
    if target.is_file():
        try:
            if target.read_text(encoding="utf-8") == content:
                return False
        except OSError:
            pass
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(content, encoding="utf-8")
    return True


def sync_tree_if_changed(source: Path, target: Path) -> bool:
    """Idempotently sync a directory tree without rewriting identical files."""
    changed = False
    target.mkdir(parents=True, exist_ok=True)
    source_files: set[Path] = set()
    for src_path in sorted(source.rglob("*")):
        rel = src_path.relative_to(source)
        dst_path = target / rel
        if src_path.is_dir():
            dst_path.mkdir(parents=True, exist_ok=True)
            continue
        source_files.add(rel)
        data = src_path.read_bytes()
        if dst_path.is_file() and dst_path.read_bytes() == data:
            continue
        dst_path.parent.mkdir(parents=True, exist_ok=True)
        dst_path.write_bytes(data)
        changed = True
    for dst_path in sorted(target.rglob("*"), reverse=True):
        rel = dst_path.relative_to(target)
        if dst_path.is_file() and rel not in source_files:
            dst_path.unlink()
            changed = True
        elif dst_path.is_dir() and not any(dst_path.iterdir()):
            dst_path.rmdir()
            changed = True
    return changed


def selected_skills(
    profile: str,
    engine_only: bool = False,
    include_ecc: bool = True,
) -> list[Path]:
    skills = []
    match_engine = ENGINE_PROFILES.get(profile)
    core_set = CORE_SKILLS if include_ecc else GAME_CORE_SKILLS
    for skill_file in sorted((REPO / "skills").glob("*/SKILL.md")):
        folder = skill_file.parent
        name = folder.name
        if not include_ecc and name in ECC_CORE_SKILLS:
            continue
        if profile == "all":
            skills.append(folder)
            continue
        is_core = name in core_set
        is_engine = bool(match_engine and match_engine(name))
        if engine_only:
            if is_engine or (profile == "core" and is_core):
                skills.append(folder)
        elif is_core or is_engine:
            skills.append(folder)
    return skills


def update_git_exclude(destination: Path, managed_names: list[str]) -> None:
    current = destination
    git_dir = None
    for candidate in (current, *current.parents):
        dot_git = candidate / ".git"
        if dot_git.is_dir():
            git_dir = dot_git
            repo_root = candidate
            break
    if git_dir is None:
        return
    try:
        rel_dest = destination.relative_to(repo_root).as_posix()
    except ValueError:
        return
    exclude_file = git_dir / "info" / "exclude"
    exclude_file.parent.mkdir(parents=True, exist_ok=True)
    existing_lines = exclude_file.read_text(encoding="utf-8").splitlines() if exclude_file.exists() else []
    existing_set = set(existing_lines)
    entries = [f"/{rel_dest}/{name}" for name in sorted(managed_names)]
    to_add = [entry for entry in entries if entry not in existing_set]
    if not to_add:
        return
    block = []
    if existing_lines and existing_lines[-1].strip():
        block.append("")
    if "# ai-game-dev-skills symlinks" not in existing_set:
        block.append("# ai-game-dev-skills symlinks")
    block.extend(to_add)
    with exclude_file.open("a", encoding="utf-8") as handle:
        handle.write("\n".join(block) + "\n")
    print(f"Added {len(to_add)} entries to {exclude_file}.")


def install(
    destination: Path,
    profile: str,
    replace_symlinks: bool = False,
    skip_existing: bool = False,
    engine_only: bool = False,
    git_exclude: bool = False,
    copy: bool = False,
    overwrite: bool = False,
    include_ecc: bool = True,
) -> None:
    destination = destination.expanduser().resolve()
    skills = selected_skills(profile, engine_only=engine_only, include_ecc=include_ecc)
    if not skills:
        raise ValueError("No matching skills found. Run this script from a complete Git checkout.")

    missing = []
    replaced = []
    skipped = []
    already_linked = []
    conflicts = []
    for source in skills:
        target = destination / source.name
        if not copy and target.is_symlink() and target.resolve() == source:
            already_linked.append(source.name)
            continue
        if target.is_symlink() or target.exists():
            if overwrite or (target.is_symlink() and (replace_symlinks or copy)):
                replaced.append((target, source))
            elif skip_existing:
                skipped.append(target)
            else:
                conflicts.append(target)
        else:
            missing.append((target, source))

    if conflicts:
        paths = "\n".join(f"  {path}" for path in conflicts)
        raise ValueError(f"Existing entries need attention before installing this profile:\n{paths}")

    destination.mkdir(parents=True, exist_ok=True)
    updated_count = 0
    for target, source in replaced:
        if copy:
            if target.is_symlink() or target.is_file():
                target.unlink()
            if sync_tree_if_changed(source, target):
                updated_count += 1
        else:
            if target.is_symlink() or target.is_file():
                target.unlink()
            else:
                shutil.rmtree(target)
            target.symlink_to(source, target_is_directory=True)
            updated_count += 1
    for target, source in missing:
        if copy:
            sync_tree_if_changed(source, target)
        else:
            target.symlink_to(source, target_is_directory=True)

    verb = "Copied" if copy else "Linked"
    re_verb = "updated" if copy else "relinked"
    parts = [f"{verb} {len(missing)}"]
    if updated_count:
        parts.append(f"{re_verb} {updated_count}")
    if copy and len(replaced) > updated_count:
        parts.append(f"unchanged {len(replaced) - updated_count}")
    if skipped:
        parts.append(f"preserved {len(skipped)} existing")
    suffix = f" ({len(already_linked)} already linked)" if not copy else ""
    print(f"{', '.join(parts)} skills in {destination}{suffix}.")

    if git_exclude:
        managed = [
            *already_linked,
            *(source.name for _, source in replaced),
            *(source.name for _, source in missing),
        ]
        update_git_exclude(destination, managed)


def install_storage_rule(target: Path) -> None:
    rule_source = REPO / "rules" / "ssd-storage-conservation.md"
    if not rule_source.is_file():
        raise ValueError(f"Bundled rule file not found: {rule_source}")
    raw_rule = rule_source.read_text(encoding="utf-8")
    match = re.search(
        r"<!--\s*storage-policy:start\s*-->\n(.*?)\n<!--\s*storage-policy:end\s*-->",
        raw_rule,
        flags=re.DOTALL,
    )
    if not match:
        raise ValueError(f"Missing storage-policy markers in {rule_source}")
    policy_body = match.group(1)

    target = target.expanduser()
    target.parent.mkdir(parents=True, exist_ok=True)
    if not target.exists():
        target.write_text(raw_rule, encoding="utf-8")
        print(f"Wrote storage rule to {target}.")
        return

    existing = target.read_text(encoding="utf-8")
    pattern = re.compile(
        r"(<!--\s*(?:codex-)?storage-policy:start\s*-->)\n.*?\n(<!--\s*(?:codex-)?storage-policy:end\s*-->)",
        flags=re.DOTALL,
    )
    if pattern.search(existing):
        updated = pattern.sub(lambda m: f"{m.group(1)}\n{policy_body}\n{m.group(2)}", existing, count=1)
    else:
        sep = "" if existing.endswith("\n\n") else ("\n" if existing.endswith("\n") else "\n\n")
        updated = f"{existing}{sep}<!-- storage-policy:start -->\n{policy_body}\n<!-- storage-policy:end -->\n"

    if updated != existing:
        target.write_text(updated, encoding="utf-8")
        print(f"Updated storage policy block in {target}.")
    else:
        print(f"Storage policy block already up to date in {target}.")


def install_plugin_bundle(
    plugin_dir: Path,
    profile: str,
    include_ecc: bool = True,
    include_clangd: bool = True,
    openarcanum_root: Path | None = None,
    sbgame_root: Path | None = None,
    opennox_root: Path | None = None,
) -> None:
    """Install a self-contained, zero-dependency Antigravity plugin bundle."""
    plugin_dir = plugin_dir.expanduser().resolve()
    plugin_dir.mkdir(parents=True, exist_ok=True)

    # 1. plugin.json
    write_if_changed(plugin_dir / "plugin.json", (REPO / "plugin.json").read_text(encoding="utf-8"))

    # 2. Skills (prune stale skills no longer in selected profile)
    skills_dst = plugin_dir / "skills"
    skills_dst.mkdir(parents=True, exist_ok=True)
    wanted = {s.name: s for s in selected_skills(profile, include_ecc=include_ecc)}
    for existing in list(skills_dst.iterdir()):
        if existing.name not in wanted:
            if existing.is_symlink() or existing.is_file():
                existing.unlink()
            else:
                shutil.rmtree(existing)
    for name, src in sorted(wanted.items()):
        sync_tree_if_changed(src, skills_dst / name)

    # 3. Curated game-dev subagents
    agents_src = REPO / "agents"
    if agents_src.is_dir():
        sync_tree_if_changed(agents_src, plugin_dir / "agents")

    # 4. Always-on plugin rule (rules/AGENTS.md)
    rule_src = REPO / "rules" / "ssd-storage-conservation.md"
    if rule_src.is_file():
        write_if_changed(plugin_dir / "rules" / "AGENTS.md", rule_src.read_text(encoding="utf-8"))

    # 5. Zero-dependency game-dev-memory & cpp-clangd MCPs + optional project oracle MCPs
    mem_src = REPO / "mcp" / "memory"
    mcp_servers: dict[str, dict] = {}
    if mem_src.is_dir():
        mem_dst = plugin_dir / "mcp" / "memory"
        sync_tree_if_changed(mem_src, mem_dst)
        mcp_servers["game-dev-memory"] = {
            "command": "node",
            "args": [str(mem_dst / "memory-mcp.mjs")],
            "env": {
                "ECC_MEMORY_HARNESS": "antigravity",
            },
        }

    clangd_src = REPO / "mcp" / "clangd"
    if include_clangd and clangd_src.is_dir():
        clangd_dst = plugin_dir / "mcp" / "clangd"
        sync_tree_if_changed(clangd_src, clangd_dst)
        mcp_servers["cpp-clangd"] = {
            "command": "node",
            "args": [str(clangd_dst / "clangd-mcp.mjs")],
        }

    if openarcanum_root is not None:
        oa_root = openarcanum_root.expanduser().resolve()
        server = oa_root / "scripts" / "oracle" / "oracle-mcp-server.mts"
        if not server.is_file():
            raise ValueError(f"OpenArcanum oracle MCP server not found at {server}")
        mcp_servers["openarcanum-oracle"] = {
            "command": "node",
            "args": [str(server)],
        }
        playtest_server = oa_root / "scripts" / "playtest" / "playtest-mcp-server.mts"
        if playtest_server.is_file():
            with_tmp = oa_root / "scripts" / "with-local-tmp.mts"
            playtest_args = (
                [str(with_tmp), "node", str(playtest_server)]
                if with_tmp.is_file()
                else [str(playtest_server)]
            )
            mcp_servers["openarcanum-playtest"] = {
                "command": "node",
                "args": playtest_args,
            }

    if sbgame_root is not None:
        server = sbgame_root.expanduser().resolve() / "tools" / "oracle-mcp" / "server.mjs"
        if not server.is_file():
            raise ValueError(f"SBGame oracle MCP server not found at {server}")
        mcp_servers["sbgame-oracle"] = {
            "command": "node",
            "args": [str(server)],
        }

    if opennox_root is not None:
        nox_root = opennox_root.expanduser().resolve()
        server = nox_root / "tools" / "nox-re-mcp" / "server.mjs"
        if not server.is_file():
            raise ValueError(f"OpenNox RE MCP server not found at {server}")
        mcp_servers["opennox-re"] = {
            "command": "node",
            "args": [str(server)],
        }
        playtest_server = nox_root / "tools" / "opennox-playtest-mcp" / "server.mjs"
        if playtest_server.is_file():
            with_tmp = nox_root / "tools" / "with-project-tmp.mjs"
            playtest_args = (
                [str(with_tmp), "node", str(playtest_server)]
                if with_tmp.is_file()
                else [str(playtest_server)]
            )
            mcp_servers["opennox-playtest"] = {
                "command": "node",
                "args": playtest_args,
            }

    if mcp_servers:
        mcp_json = json.dumps({"mcpServers": mcp_servers}, indent=2) + "\n"
        write_if_changed(plugin_dir / "mcp_config.json", mcp_json)

    agent_count = len(list((plugin_dir / "agents").glob("*.md"))) if (plugin_dir / "agents").is_dir() else 0
    print(
        f"Installed Antigravity plugin at {plugin_dir} "
        f"(profile={profile}, skills={len(wanted)}, agents={agent_count}, mcps={list(mcp_servers)})."
    )


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--profile", choices=PROFILES, default="all")
    parser.add_argument(
        "--dest", type=Path, default=None,
        help="Skill directory (default: ~/.agents/skills, or PROJECT/.agents/skills with --codex-project).",
    )
    parser.add_argument(
        "--copy",
        action="store_true",
        help="Copy real skill directories instead of creating symlinks (recommended for workspace .agents/skills so sandboxed agents can read them).",
    )
    parser.add_argument(
        "--overwrite",
        action="store_true",
        help="Replace existing skill directories or symlinks in the destination directory.",
    )
    parser.add_argument(
        "--replace-symlinks",
        action="store_true",
        help="Update existing symlinks in the destination directory to point to this checkout.",
    )
    parser.add_argument(
        "--skip-existing",
        action="store_true",
        help="Keep existing directories or symlinks in destination and install only missing skills.",
    )
    parser.add_argument(
        "--engine-only",
        action="store_true",
        help="Install only engine-specific skills for the selected profile (omit shared core skills).",
    )
    parser.add_argument(
        "--no-ecc",
        action="store_true",
        help="Exclude the 17 curated ECC engineering skills from core/all installs.",
    )
    parser.add_argument(
        "--git-exclude",
        action="store_true",
        help="Add installed skill paths to the target repository's .git/info/exclude so git status stays clean.",
    )
    parser.add_argument(
        "--install-rule",
        action="append",
        type=Path,
        default=[],
        metavar="FILE",
        help="Create or update the <!-- storage-policy:start/end --> SSD wearout & space conservation rule block in FILE.",
    )
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument(
        "--install-plugin",
        nargs="?",
        const=Path.home() / ".gemini" / "config" / "plugins" / "ai-game-dev-skills",
        type=Path,
        default=None,
        metavar="DIR",
        help="Install a complete Antigravity plugin bundle (skills, 16 agents, storage rule, and MCP config) into DIR (defaults to ~/.gemini/config/plugins/ai-game-dev-skills).",
    )
    mode.add_argument(
        "--install-codex", action="store_true",
        help="Install copied skills and bundled MCP servers for Codex (Python 3.11+); preserve unrelated settings.",
    )
    parser.add_argument(
        "--codex-home", type=Path,
        help="Codex configuration root (default: CODEX_HOME, otherwise ~/.codex). Does not redirect user skills.",
    )
    scope = parser.add_mutually_exclusive_group()
    scope.add_argument(
        "--codex-project", type=Path, metavar="DIR",
        help="Install into DIR/.codex/config.toml and DIR/.agents/skills; Codex requires a trusted project.",
    )
    scope.add_argument(
        "--codex-profile", metavar="NAME",
        help="Target CODEX_HOME/NAME.config.toml (Codex 0.134.0+); separate from the --profile skill selection.",
    )
    parser.add_argument(
        "--node-command", metavar="EXECUTABLE",
        help="Codex MCP Node executable (default: node on PATH). One executable, not a shell command.",
    )
    parser.add_argument(
        "--clangd-bin", metavar="EXECUTABLE",
        help="Set CLANGD_BIN for Codex's cpp-clangd MCP; default: inherit CLANGD_BIN or use clangd on PATH.",
    )
    parser.add_argument(
        "--dry-run", action="store_true",
        help="Preview a Codex install or rollback without creating directories, backups, or files.",
    )
    parser.add_argument(
        "--rollback", nargs="?", const="latest", metavar="REVISION",
        help="With --install-codex, undo the latest applied transaction (or its printed revision ID).",
    )
    parser.add_argument(
        "--no-clangd",
        action="store_true",
        help="Exclude the zero-dependency cpp-clangd MCP server from --install-plugin or --install-codex.",
    )
    parser.add_argument(
        "--openarcanum-root",
        type=Path,
        default=None,
        metavar="DIR",
        help="Optional OpenArcanum checkout path to register openarcanum-oracle for Antigravity or Codex.",
    )
    parser.add_argument(
        "--sbgame-root",
        type=Path,
        default=None,
        metavar="DIR",
        help="Optional SBGame checkout path to register sbgame-oracle for Antigravity or Codex.",
    )
    parser.add_argument(
        "--opennox-root",
        type=Path,
        default=None,
        metavar="DIR",
        help="Optional OpenNox checkout path to register opennox-re (and opennox-playtest when present) for Antigravity or Codex.",
    )
    args = parser.parse_args()
    codex_only = (
        args.codex_home is not None or args.codex_project is not None
        or args.codex_profile is not None or args.node_command is not None
        or args.clangd_bin is not None or args.dry_run or args.rollback is not None
    )
    if codex_only and not args.install_codex:
        parser.error("--codex-*, --node-command, --clangd-bin, --dry-run, and --rollback require --install-codex")
    if args.install_codex:
        incompatible = [name for name, enabled in (
            ("--overwrite", args.overwrite), ("--replace-symlinks", args.replace_symlinks),
            ("--skip-existing", args.skip_existing), ("--git-exclude", args.git_exclude),
            ("--install-rule", args.install_rule),
        ) if enabled]
        if incompatible:
            parser.error(
                f"{', '.join(incompatible)} cannot be combined with --install-codex; "
                "Codex updates use ownership checks and transactional rollback"
            )
        if sys.version_info < (3, 11):
            parser.error("--install-codex requires Python 3.11 or newer (standard-library TOML validation)")
        if args.rollback is not None and (
            args.dest is not None or args.profile != "all" or args.engine_only or args.no_ecc
            or args.no_clangd or args.node_command is not None or args.clangd_bin is not None
            or args.openarcanum_root is not None or args.sbgame_root is not None
            or args.opennox_root is not None or args.copy
        ):
            parser.error("--rollback accepts only Codex scope options and --dry-run, not installation options")
    include_ecc = not args.no_ecc
    try:
        if args.install_codex:
            # Keep the newer Python/TOML requirement local to the new mode.
            # A preview must not leave a __pycache__ in the source checkout.
            sys.dont_write_bytecode = True
            from codex_install import install_codex, rollback_codex

            codex_home = args.codex_home or Path(os.environ.get("CODEX_HOME") or Path.home() / ".codex")
            if args.rollback is not None:
                rollback_codex(
                    codex_home,
                    project_root=args.codex_project,
                    codex_profile=args.codex_profile,
                    revision=args.rollback,
                    dry_run=args.dry_run,
                )
            else:
                skills_dir = args.dest or (
                    (args.codex_project if args.codex_project is not None else Path.home())
                    / ".agents" / "skills"
                )
                install_codex(
                    REPO,
                    selected_skills(args.profile, engine_only=args.engine_only, include_ecc=include_ecc),
                    codex_home=codex_home,
                    skills_dir=skills_dir,
                    project_root=args.codex_project,
                    codex_profile=args.codex_profile,
                    include_clangd=not args.no_clangd,
                    node_command=args.node_command if args.node_command is not None else "node",
                    clangd_bin=args.clangd_bin,
                    openarcanum_root=args.openarcanum_root,
                    sbgame_root=args.sbgame_root,
                    opennox_root=args.opennox_root,
                    dry_run=args.dry_run,
                )
        elif args.install_plugin is not None:
            install_plugin_bundle(
                args.install_plugin,
                args.profile,
                include_ecc=include_ecc,
                include_clangd=not args.no_clangd,
                openarcanum_root=args.openarcanum_root,
                sbgame_root=args.sbgame_root,
                opennox_root=args.opennox_root,
            )
        else:
            install(
                args.dest or Path.home() / ".agents" / "skills",
                args.profile,
                replace_symlinks=args.replace_symlinks,
                skip_existing=args.skip_existing,
                engine_only=args.engine_only,
                git_exclude=args.git_exclude,
                copy=args.copy,
                overwrite=args.overwrite,
                include_ecc=include_ecc,
            )
        for rule_target in args.install_rule:
            install_storage_rule(rule_target)
    except (OSError, RuntimeError, ValueError) as error:
        parser.exit(1, f"{error}\n")


if __name__ == "__main__":
    main()
