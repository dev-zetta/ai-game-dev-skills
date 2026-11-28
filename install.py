"""Link the bundled skills into one of Codex's skill discovery directories."""

import argparse
from pathlib import Path


REPO = Path(__file__).resolve().parent


def selected_skills(profile: str) -> list[Path]:
    skills = []
    for skill_file in sorted((REPO / "skills").glob("*/SKILL.md")):
        folder = skill_file.parent
        if profile == "sbgame" and folder.name.startswith("pixijs"):
            continue
        if profile == "openarcanum" and folder.name == "sbgame-renderer-profiling":
            continue
        skills.append(folder)
    return skills


def install(destination: Path, profile: str) -> None:
    destination = destination.expanduser().resolve()
    skills = selected_skills(profile)
    if not skills:
        raise ValueError("No bundled skills found. Run this script from a complete Git checkout.")

    missing = []
    conflicts = []
    for source in skills:
        link = destination / source.name
        if link.is_symlink() and link.resolve() == source:
            continue
        if link.is_symlink() or link.exists():
            conflicts.append(link)
        else:
            missing.append((link, source))

    if conflicts:
        paths = "\n".join(f"  {path}" for path in conflicts)
        raise ValueError(f"Existing entries need attention before linking this profile:\n{paths}")

    destination.mkdir(parents=True, exist_ok=True)
    for link, source in missing:
        link.symlink_to(source, target_is_directory=True)

    print(f"Linked {len(missing)} skills in {destination} ({len(skills) - len(missing)} already linked).")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--profile", choices=("all", "openarcanum", "sbgame"), default="all")
    parser.add_argument("--dest", type=Path, default=Path.home() / ".agents" / "skills")
    args = parser.parse_args()
    try:
        install(args.dest, args.profile)
    except (OSError, RuntimeError, ValueError) as error:
        parser.exit(1, f"{error}\n")


if __name__ == "__main__":
    main()
