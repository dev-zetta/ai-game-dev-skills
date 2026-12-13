"""Link or copy the bundled skills (and optional SSD storage rule) into agent discovery directories."""

import argparse
import re
import shutil
from pathlib import Path


REPO = Path(__file__).resolve().parent

CORE_SKILLS = frozenset({
    "ai-behavior-trees-utility-ai",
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

OPENARCANUM_SKILLS = frozenset({
    "arcanum-oracle-audit",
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
    "opennox-microprofiler",
    "opennox-smoke-verify",
    "opennox-renderer-diagnostics",
    "opennox-release-qualification",
})

ENGINE_PROFILES: dict[str, callable] = {
    "core": lambda name: False,
    "openarcanum": lambda name: name.startswith("pixijs") or name in OPENARCANUM_SKILLS,
    "sbgame": lambda name: name in SBGAME_SKILLS,
    "opennox": lambda name: name in OPENNOX_SKILLS,
    "uniginex": lambda name: name == "heavenbench-verify",
    "tes3mp": lambda name: name == "mwnet-release-validation",
}

PROFILES = ("all", "core", "openarcanum", "sbgame", "opennox", "uniginex", "tes3mp")


def selected_skills(profile: str, engine_only: bool = False) -> list[Path]:
    skills = []
    match_engine = ENGINE_PROFILES.get(profile)
    for skill_file in sorted((REPO / "skills").glob("*/SKILL.md")):
        folder = skill_file.parent
        name = folder.name
        if profile == "all":
            skills.append(folder)
            continue
        is_core = name in CORE_SKILLS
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
) -> None:
    destination = destination.expanduser().resolve()
    skills = selected_skills(profile, engine_only=engine_only)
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
    for target, source in replaced:
        if target.is_symlink() or target.is_file():
            target.unlink()
        else:
            shutil.rmtree(target)
        if copy:
            shutil.copytree(source, target)
        else:
            target.symlink_to(source, target_is_directory=True)
    for target, source in missing:
        if copy:
            shutil.copytree(source, target)
        else:
            target.symlink_to(source, target_is_directory=True)

    verb = "Copied" if copy else "Linked"
    re_verb = "updated" if copy else "relinked"
    parts = [f"{verb} {len(missing)}"]
    if replaced:
        parts.append(f"{re_verb} {len(replaced)}")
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


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--profile", choices=PROFILES, default="all")
    parser.add_argument("--dest", type=Path, default=Path.home() / ".agents" / "skills")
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
        help="Create or update the <!-- storage-policy:start/end --> SSD wearout & space conservation rule block in FILE (may be passed multiple times, e.g. ~/.codex/AGENTS.md or ~/.gemini/config/plugins/codex-import/rules/codex.md).",
    )
    args = parser.parse_args()
    try:
        install(
            args.dest,
            args.profile,
            replace_symlinks=args.replace_symlinks,
            skip_existing=args.skip_existing,
            engine_only=args.engine_only,
            git_exclude=args.git_exclude,
            copy=args.copy,
            overwrite=args.overwrite,
        )
        for rule_target in args.install_rule:
            install_storage_rule(rule_target)
    except (OSError, RuntimeError, ValueError) as error:
        parser.exit(1, f"{error}\n")


if __name__ == "__main__":
    main()
