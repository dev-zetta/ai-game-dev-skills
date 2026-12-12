"""Link the bundled skills into an Antigravity / agent skill discovery directory."""

import argparse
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
    "typescript-realtime-performance",
    "web-game-foundations",
    "webgpu-webgl-vulkan-optimization",
})

ENGINE_PROFILES: dict[str, callable] = {
    "core": lambda name: False,
    "openarcanum": lambda name: name.startswith("pixijs"),
    "sbgame": lambda name: name == "sbgame-renderer-profiling",
    "opennox": lambda name: name in {"nox-reimplementation", "opennox-smoke-verify"},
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


def update_git_exclude(destination: Path, linked_names: list[str]) -> None:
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
    entries = [f"/{rel_dest}/{name}" for name in sorted(linked_names)]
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
        link = destination / source.name
        if link.is_symlink() and link.resolve() == source:
            already_linked.append(source.name)
            continue
        if link.is_symlink() and replace_symlinks:
            replaced.append((link, source))
        elif link.is_symlink() or link.exists():
            if skip_existing:
                skipped.append(link)
            else:
                conflicts.append(link)
        else:
            missing.append((link, source))

    if conflicts:
        paths = "\n".join(f"  {path}" for path in conflicts)
        raise ValueError(f"Existing entries need attention before linking this profile:\n{paths}")

    destination.mkdir(parents=True, exist_ok=True)
    for link, source in replaced:
        link.unlink()
        link.symlink_to(source, target_is_directory=True)
    for link, source in missing:
        link.symlink_to(source, target_is_directory=True)

    parts = [f"Linked {len(missing)}"]
    if replaced:
        parts.append(f"relinked {len(replaced)}")
    if skipped:
        parts.append(f"preserved {len(skipped)} existing")
    print(f"{', '.join(parts)} skills in {destination} ({len(already_linked)} already linked).")

    if git_exclude:
        managed = [
            *already_linked,
            *(source.name for _, source in replaced),
            *(source.name for _, source in missing),
        ]
        update_git_exclude(destination, managed)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--profile", choices=PROFILES, default="all")
    parser.add_argument("--dest", type=Path, default=Path.home() / ".agents" / "skills")
    parser.add_argument(
        "--replace-symlinks",
        action="store_true",
        help="Update existing symlinks in the destination directory to point to this checkout.",
    )
    parser.add_argument(
        "--skip-existing",
        action="store_true",
        help="Keep existing directories or symlinks in destination and link only missing skills.",
    )
    parser.add_argument(
        "--engine-only",
        action="store_true",
        help="Link only engine-specific skills for the selected profile (omit shared core skills).",
    )
    parser.add_argument(
        "--git-exclude",
        action="store_true",
        help="Add linked skill paths to the target repository's .git/info/exclude so git status stays clean.",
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
        )
    except (OSError, RuntimeError, ValueError) as error:
        parser.exit(1, f"{error}\n")


if __name__ == "__main__":
    main()
