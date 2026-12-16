"""Conservative, dependency-free Codex installation and transaction rollback.

Only the launch tables between our markers are owned in config.toml. Everything
else is copied file by file and recorded in a private manifest. Planning never
creates directories, launches a process, or reads environment variable values.
"""

from __future__ import annotations

import base64
import copy
from contextlib import contextmanager
from dataclasses import dataclass
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import re
import stat
import tempfile
import tomllib
import uuid


BEGIN_MARKER = "# >>> ai-game-dev-skills managed MCPs >>>"
END_MARKER = "# <<< ai-game-dev-skills managed MCPs <<<"
SCHEMA = 1
_REVISION = re.compile(r"[0-9]{8}T[0-9]{6}Z-[0-9a-f]{12}\Z")
_NAME = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]*\Z")


def _absolute(path: Path) -> Path:
    # Do not resolve symlinks away before the write-safety checks.
    return Path(os.path.abspath(os.path.expanduser(os.fspath(path))))


def _safe_path(path: Path) -> None:
    """Reject symlinks (including dangling ones) and non-directory ancestors."""
    for candidate in (*reversed(path.parents), path):
        if candidate.is_symlink():
            raise ValueError(f"Refusing a symlink in an installation path: {candidate}")
        if candidate != path and candidate.exists() and not candidate.is_dir():
            raise ValueError(f"Installation parent is not a directory: {candidate}")


def _hash(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _json(data: dict) -> bytes:
    return (json.dumps(data, indent=2, sort_keys=True, ensure_ascii=False) + "\n").encode("utf-8")


@dataclass(frozen=True)
class Snapshot:
    data: bytes
    mode: int
    mtime_ns: int | None = None

    def record(self) -> dict:
        return {"data": base64.b64encode(self.data).decode("ascii"),
                "sha256": _hash(self.data), "mode": self.mode, "mtime_ns": self.mtime_ns}

    @classmethod
    def from_record(cls, record: dict | None) -> Snapshot | None:
        if record is None:
            return None
        if not isinstance(record, dict):
            raise ValueError("Invalid file snapshot in the rollback journal.")
        try:
            data = base64.b64decode(record["data"], validate=True)
            mode = record["mode"]
            mtime = record.get("mtime_ns")
            if (_hash(data) != record["sha256"] or type(mode) is not int
                    or not 0 <= mode <= 0o777 or (mtime is not None and type(mtime) is not int)):
                raise ValueError
        except (KeyError, TypeError, ValueError) as error:
            raise ValueError("Invalid file snapshot in the rollback journal.") from error
        return cls(data, mode, mtime)


@dataclass(frozen=True)
class Change:
    path: Path
    before: Snapshot | None
    after: Snapshot | None
    kind: str = "file"


@dataclass(frozen=True)
class Layout:
    scope: Path
    config: Path
    install_dir: Path
    bundle: Path
    manifest: Path
    backups: Path
    lock: Path


def _layout(codex_home: Path, project_root: Path | None, codex_profile: str | None) -> Layout:
    if project_root is not None and codex_profile is not None:
        raise ValueError("Choose a project installation or a named Codex profile, not both.")
    if codex_profile is not None and not re.fullmatch(r"[A-Za-z0-9_-]+", codex_profile):
        raise ValueError("Codex profile names may contain only letters, numbers, hyphens and underscores.")
    if project_root is not None:
        project_root = _absolute(project_root)
        _safe_path(project_root)
        if not project_root.is_dir():
            raise ValueError(f"Project root must be an existing directory: {project_root}")
    scope = project_root / ".codex" if project_root is not None else _absolute(codex_home)
    config = scope / (f"{codex_profile}.config.toml" if codex_profile else "config.toml")
    install_dir = scope / "ai-game-dev-skills" / (f"profile-{codex_profile}" if codex_profile else "default")
    result = Layout(scope, config, install_dir, install_dir / "bundle",
                    install_dir / "manifest.json", install_dir / "backups",
                    scope / "ai-game-dev-skills" / ".installer.lock")
    for path in (result.config, result.bundle, result.manifest, result.backups, result.lock):
        _safe_path(path)
    return result


def _snapshot(path: Path) -> Snapshot | None:
    _safe_path(path)
    try:
        info = path.stat()
    except FileNotFoundError:
        return None
    if not stat.S_ISREG(info.st_mode):
        raise ValueError(f"Expected a regular file: {path}")
    return Snapshot(path.read_bytes(), stat.S_IMODE(info.st_mode), info.st_mtime_ns)


def _same(left: Snapshot | None, right: Snapshot | None) -> bool:
    if left is None or right is None:
        return left is right
    return left.data == right.data and left.mode == right.mode


def _parse_toml(text: str, path: Path) -> dict:
    try:
        return tomllib.loads(text)
    except tomllib.TOMLDecodeError as error:
        raise ValueError(f"Invalid TOML in {path}; no files changed: {error}") from error


def _text(snapshot: Snapshot | None, path: Path) -> str:
    try:
        return snapshot.data.decode("utf-8") if snapshot else ""
    except UnicodeDecodeError as error:
        raise ValueError(f"Expected UTF-8 text in {path}.") from error


def _block_span(text: str) -> tuple[int, int] | None:
    """Find marker *comments*, ignoring identical lines inside TOML strings.

    The caller validates TOML first. This small lexer only tracks string/comment
    boundaries; tomllib remains responsible for all TOML grammar validation.
    """
    found: dict[str, list[tuple[int, int]]] = {BEGIN_MARKER: [], END_MARKER: []}
    quote: str | None = None
    offset = 0
    for line in text.splitlines(keepends=True):
        if quote is None and line.rstrip("\r\n") in found:
            found[line.rstrip("\r\n")].append((offset, offset + len(line)))
        i = 0
        while i < len(line):
            char = line[i]
            if quote is None:
                if char == "#":
                    break
                if char in "\"'":
                    quote = char * 3 if line.startswith(char * 3, i) else char
                    i += len(quote)
                    continue
            elif quote in ('"', '"""') and char == "\\":
                i += 2
                continue
            elif len(quote) == 1 and char == quote:
                quote = None
            elif len(quote) == 3 and line.startswith(quote, i):
                # TOML allows one or two literal quotes immediately before the
                # closing triple quote; consume the complete run of 3-5 quotes.
                end = i + 3
                while end < len(line) and line[end] == quote[0]:
                    end += 1
                quote = None
                i = end
                continue
            i += 1
        offset += len(line)
    starts, ends = found[BEGIN_MARKER], found[END_MARKER]
    if not starts and not ends:
        return None
    if len(starts) != 1 or len(ends) != 1 or starts[0][0] >= ends[0][0]:
        raise ValueError("Malformed or duplicate ai-game-dev-skills managed markers; no files changed.")
    return starts[0][0], ends[0][1]


def _managed_tables(text: str, path: Path) -> tuple[dict, tuple[int, int] | None]:
    parsed = _parse_toml(text, path)
    span = _block_span(text)
    if span:
        tables = _parse_toml(text[span[0]:span[1]], path).get("mcp_servers", {})
        if not isinstance(tables, dict) or not tables:
            raise ValueError(f"The managed MCP block is empty or invalid in {path}.")
        all_servers = parsed.get("mcp_servers", {})
        if not isinstance(all_servers, dict) or any(all_servers.get(k) != v for k, v in tables.items()):
            raise ValueError(f"Managed MCP settings were changed outside the marker block in {path}.")
    return parsed, span


def _render_servers(servers: dict[str, dict]) -> str:
    lines = [BEGIN_MARKER]
    for name, settings in servers.items():
        table = f"mcp_servers.{json.dumps(name)}"
        lines.extend([f"[{table}]"])
        for key in ("command", "args", "cwd", "env_vars"):
            if key in settings:
                lines.append(f"{key} = {json.dumps(settings[key], ensure_ascii=False)}")
        if settings.get("env"):
            lines.append(f"[{table}.env]")
            for key, value in settings["env"].items():
                lines.append(f"{key} = {json.dumps(value, ensure_ascii=False)}")
        lines.append("")
    lines.append(END_MARKER)
    return "\n".join(lines) + "\n"


def _configuration(layout: Layout, manifest: dict | None, block: str) -> Change:
    before = _snapshot(layout.config)
    text = _text(before, layout.config)
    parsed, span = _managed_tables(text, layout.config)
    if manifest:
        if not span or text[span[0]:span[1]] != manifest["config_block"]:
            raise ValueError(f"Managed MCP configuration drift in {layout.config}. Restore the managed block before updating.")
    elif span:
        raise ValueError(f"An unowned managed block already exists in {layout.config}. Restore its manifest or choose another target.")
    outside = text[:span[0]] + text[span[1]:] if span else text
    outside_servers = _parse_toml(outside, layout.config).get("mcp_servers", {})
    desired_servers = _parse_toml(block, layout.config)["mcp_servers"]
    if not isinstance(outside_servers, dict):
        raise ValueError(f"mcp_servers is not a TOML table in {layout.config}.")
    collisions = set(outside_servers) & set(desired_servers)
    if collisions:
        raise ValueError(f"Unmanaged MCP server name collision in {layout.config}: {', '.join(sorted(collisions))}. Rename or move those entries before installing.")
    if span:
        updated = text[:span[0]] + block + text[span[1]:]
    else:
        separator = ("\n" if text.endswith("\n") else "\n\n") if text else ""
        updated = text + separator + block
    _managed_tables(updated, layout.config)
    return Change(layout.config, before, Snapshot(updated.encode("utf-8"), before.mode if before else 0o600), "config")


def _load_json(path: Path) -> dict | None:
    snapshot = _snapshot(path)
    if snapshot is None:
        return None
    try:
        result = json.loads(snapshot.data)
    except (UnicodeDecodeError, json.JSONDecodeError) as error:
        raise ValueError(f"Invalid installer state in {path}; restore a known-good copy.") from error
    if not isinstance(result, dict) or type(result.get("schema")) is not int or result["schema"] != SCHEMA:
        raise ValueError(f"Unsupported installer state in {path}.")
    return result


def _owned_path(path: str, layout: Layout, skills_dir: Path, skill_names: list[str]) -> Path:
    candidate = _absolute(Path(path))
    if str(candidate) != path:
        raise ValueError(f"Non-canonical path in installer state: {path}")
    allowed = candidate.is_relative_to(layout.bundle) and candidate != layout.bundle
    allowed |= any(candidate.is_relative_to(skills_dir / name) and candidate != skills_dir / name
                   for name in skill_names)
    if not allowed:
        raise ValueError(f"Path outside the installer's owned files in its state: {path}")
    _safe_path(candidate)
    return candidate


def _load_manifest(layout: Layout, skills_dir: Path | None = None) -> dict | None:
    manifest = _load_json(layout.manifest)
    if manifest is None:
        return None
    try:
        recorded_skills = _absolute(Path(manifest["skills_dir"]))
        _safe_path(recorded_skills)
        if (manifest["config_path"] != str(layout.config) or manifest["bundle_dir"] != str(layout.bundle)
                or str(recorded_skills) != manifest["skills_dir"]):
            raise ValueError("Installation state belongs to another location; reinstall independently on each PC.")
        if skills_dir is not None and recorded_skills != skills_dir:
            raise ValueError(f"This installation manages skills in {recorded_skills}. Use that --dest or roll it back first.")
        names = manifest["skill_names"]
        if (not isinstance(names, list) or not names
                or any(not isinstance(n, str) or not _NAME.fullmatch(n) for n in names)
                or len(set(names)) != len(names)):
            raise ValueError("Invalid owned skill names in installer state.")
        if not isinstance(manifest["files"], dict) or not isinstance(manifest["directories"], list):
            raise ValueError("Invalid managed file list in installer state.")
        for path, record in manifest["files"].items():
            _owned_path(path, layout, recorded_skills, names)
            if (not isinstance(record, dict) or not re.fullmatch(r"[0-9a-f]{64}", record.get("sha256", ""))
                    or type(record.get("mode")) is not int or not 0 <= record["mode"] <= 0o777):
                raise ValueError("Invalid managed file digest in installer state.")
        for path in manifest["directories"]:
            candidate = _absolute(Path(path))
            if str(candidate) != path:
                raise ValueError(f"Non-canonical directory in installer state: {path}")
            if candidate != layout.bundle and candidate not in [recorded_skills / n for n in names]:
                _owned_path(path, layout, recorded_skills, names)
            _safe_path(candidate)
        if (not isinstance(manifest["history"], list)
                or any(not isinstance(r, str) or not _REVISION.fullmatch(r) for r in manifest["history"])
                or len(set(manifest["history"])) != len(manifest["history"])):
            raise ValueError("Invalid rollback history in installer state.")
        if not isinstance(manifest["config_block"], str) or not _block_span(manifest["config_block"]):
            raise ValueError("Invalid managed MCP block in installer state.")
    except (KeyError, TypeError) as error:
        raise ValueError(f"Incomplete installer state in {layout.manifest}.") from error
    return manifest


def _pending(layout: Layout) -> list[tuple[Path, dict]]:
    if not layout.backups.exists():
        return []
    result = []
    for path in sorted(layout.backups.glob("*.json")):
        journal = _load_json(path)
        if not journal:
            continue
        revision = journal.get("revision")
        if (not isinstance(revision, str) or not _REVISION.fullmatch(revision)
                or path.name != f"{revision}.json" or journal.get("config_path") != str(layout.config)):
            raise ValueError(f"Invalid or relocated rollback journal: {path}")
        if journal.get("status") in ("prepared", "rolling_back"):
            result.append((path, journal))
    return result


def _command(value: str, label: str) -> str:
    if not isinstance(value, str) or not value.strip() or any(c in value for c in "\0\r\n"):
        raise ValueError(f"{label} must name one executable, not a shell command.")
    if "/" in value or "\\" in value:
        return str(_absolute(Path(value)))
    if any(c.isspace() for c in value) or value.startswith("-"):
        raise ValueError(f"{label} must name one executable, not a shell command.")
    return value


def _sources(source: Path, target: Path) -> dict[Path, Snapshot]:
    if source.is_symlink() or not source.is_dir():
        raise ValueError(f"Bundled source directory is missing or symlinked: {source}")
    result = {}
    for path in sorted(source.rglob("*")):
        if path.is_symlink():
            raise ValueError(f"Refusing to copy a symlink from bundled sources: {path}")
        if path.is_dir():
            continue
        if not path.is_file():
            raise ValueError(f"Unsupported bundled source file: {path}")
        result[target / path.relative_to(source)] = Snapshot(
            path.read_bytes(), 0o755 if path.stat().st_mode & 0o111 else 0o644)
    return result


def _server_settings(layout: Layout, node_command: str, project_root: Path | None,
                     include_clangd: bool, clangd_bin: str | None,
                     oracle_roots: dict[str, tuple[Path | None, str]]) -> dict[str, dict]:
    memory = {
        "command": node_command,
        "args": [str(layout.bundle / "mcp" / "memory" / "memory-mcp.mjs")],
        "env_vars": ["ECC_MEMORY_PROJECT_ROOT", "ECC_MEMORY_USER_ROOT", "ECC_MEMORY_ALLOW_USER_SCOPE"],
        "env": {"ECC_MEMORY_HARNESS": "codex"},
    }
    if project_root is not None:
        memory["cwd"] = str(project_root)
    servers = {"game-dev-memory": memory}
    if include_clangd:
        clangd = {
            "command": node_command,
            "args": [str(layout.bundle / "mcp" / "clangd" / "clangd-mcp.mjs")],
            "env_vars": ["CLANGD_PROJECT_ROOT", "CLANGD_COMPILE_COMMANDS_DIR"],
        }
        if clangd_bin is not None:
            clangd["env"] = {"CLANGD_BIN": _command(clangd_bin, "--clangd-bin")}
        else:
            clangd["env_vars"].insert(0, "CLANGD_BIN")
        if project_root is not None:
            clangd["cwd"] = str(project_root)
        servers["cpp-clangd"] = clangd
    for name, (root, relative) in oracle_roots.items():
        if root is None:
            continue
        root = root.expanduser().resolve()
        script = root / relative
        if not script.is_file():
            raise ValueError(f"{name} MCP server not found at {script}")
        servers[name] = {"command": node_command, "args": [str(script)], "cwd": str(root)}
    return servers


def _check_inherited(codex_home: Path, layout: Layout, server_names: set[str]) -> None:
    base = _absolute(codex_home) / "config.toml"
    if base == layout.config:
        return
    snapshot = _snapshot(base)
    parsed = _parse_toml(_text(snapshot, base), base)
    servers = parsed.get("mcp_servers", {})
    if not isinstance(servers, dict):
        raise ValueError(f"mcp_servers is not a table in inherited config {base}.")
    http_keys = {"url", "bearer_token_env_var", "http_headers", "env_http_headers", "oauth"}
    for name in server_names & servers.keys():
        if not isinstance(servers[name], dict) or http_keys & servers[name].keys():
            raise ValueError(f"Inherited MCP server {name!r} in {base} uses incompatible transport settings. Resolve this name collision first.")


def _ensure_disjoint(repo: Path, skills_dir: Path, layout: Layout) -> None:
    if (layout.config.is_relative_to(skills_dir) or skills_dir.is_relative_to(layout.install_dir)
            or layout.install_dir.is_relative_to(skills_dir)):
        raise ValueError("Skill destination overlaps Codex configuration or installer state.")
    for target in (skills_dir, layout.bundle):
        for source in (repo / "skills", repo / "mcp", repo / "licenses"):
            if target.is_relative_to(source) or source.is_relative_to(target):
                raise ValueError(f"Install destination overlaps bundled sources: {target}")


def _file_parents(files: dict[Path, Snapshot], layout: Layout, skills_dir: Path) -> set[Path]:
    result = set()
    for path in files:
        boundary = layout.bundle.parent if path.is_relative_to(layout.bundle) else skills_dir
        for parent in path.parents:
            if parent == boundary:
                break
            result.add(parent)
    return result


def _mkdirs(path: Path, created: set[Path], mode: int = 0o755) -> None:
    _safe_path(path)
    pending = []
    current = path
    while not current.exists():
        pending.append(current)
        current = current.parent
    if not current.is_dir():
        raise ValueError(f"Installation parent is not a directory: {current}")
    for directory in reversed(pending):
        directory.mkdir(mode=mode)
        created.add(directory)


def _prune_empty(paths) -> None:
    for path in sorted(set(paths), key=lambda p: len(p.parts), reverse=True):
        _safe_path(path)
        if path.is_dir():
            try:
                path.rmdir()
            except OSError:
                # User-added files and directories are never recursively removed.
                pass


def _fsync_directory(path: Path) -> None:
    if os.name == "posix":
        descriptor = os.open(path, os.O_RDONLY | getattr(os, "O_DIRECTORY", 0))
        try:
            os.fsync(descriptor)
        finally:
            os.close(descriptor)


def _atomic_write(path: Path, data: bytes, mode: int = 0o600) -> None:
    """Write in the destination filesystem, then atomically replace one file."""
    _safe_path(path)
    fd, temporary = tempfile.mkstemp(prefix=f".{path.name}.", suffix=".tmp", dir=path.parent)
    try:
        with os.fdopen(fd, "wb") as handle:
            handle.write(data)
            handle.flush()
            os.chmod(temporary, mode)
            os.fsync(handle.fileno())
        os.replace(temporary, path)
        _fsync_directory(path.parent)
    finally:
        if os.path.exists(temporary):
            os.unlink(temporary)


def _apply_change(change: Change, *, restore: bool = False) -> None:
    """Single mutation seam, also used to fault-inject interrupted writes in tests."""
    target = change.before if restore else change.after
    if target is None:
        _safe_path(change.path)
        change.path.unlink(missing_ok=True)
    else:
        _atomic_write(change.path, target.data, target.mode)
        if target.mtime_ns is not None:
            os.utime(change.path, ns=(target.mtime_ns, target.mtime_ns))


@contextmanager
def _lock(layout: Layout, created: set[Path]):
    _mkdirs(layout.lock.parent, created, 0o700)
    try:
        fd = os.open(layout.lock, os.O_WRONLY | os.O_CREAT | os.O_EXCL | getattr(os, "O_NOFOLLOW", 0), 0o600)
    except FileExistsError as error:
        raise ValueError(f"Another installer transaction holds {layout.lock}. If it stopped, verify that before removing the stale lock.") from error
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as handle:
            handle.write(f"pid={os.getpid()}\n")
        yield
    finally:
        layout.lock.unlink(missing_ok=True)


def _change_record(change: Change) -> dict:
    return {"path": str(change.path), "kind": change.kind,
            "before": change.before.record() if change.before else None,
            "after": change.after.record() if change.after else None}


def _execute(layout: Layout, changes: list[Change], journal: dict, journal_path: Path,
             *, rollback: bool = False, prune: set[Path] | None = None) -> None:
    created: set[Path] = set()
    applied: list[Change] = []
    original_journal = copy.deepcopy(journal)
    succeeded = False
    try:
        with _lock(layout, created):
            for change in changes:
                if not _same(_snapshot(change.path), change.before):
                    raise ValueError(f"File changed while planning; rerun the installer: {change.path}")
            _mkdirs(layout.backups, created, 0o700)
            for change in changes:
                if change.after is not None:
                    _mkdirs(change.path.parent, created, 0o700 if change.path.is_relative_to(layout.install_dir) else 0o755)
            if rollback:
                journal["status"] = "rolling_back"
                # Persist the concrete reverse plan as well. A config rollback
                # may preserve later edits outside our block, so its target
                # bytes can differ from the original install's before-image.
                journal["rollback_changes"] = [_change_record(change) for change in changes]
            else:
                if journal_path.exists():
                    raise ValueError(f"Rollback journal already exists: {journal_path}")
                journal["created_dirs"] = [str(p) for p in sorted(created)]
                journal["status"] = "prepared"
            _atomic_write(journal_path, _json(journal))
            try:
                for change in changes:
                    if not _same(_snapshot(change.path), change.before):
                        raise ValueError(f"File changed during installation: {change.path}")
                    applied.append(change)
                    _apply_change(change)
                _prune_empty(prune or set())
                journal["status"] = "rolled_back" if rollback else "committed"
                _atomic_write(journal_path, _json(journal))
                succeeded = True
            except BaseException as error:
                recovery_errors = []
                for change in reversed(applied):
                    try:
                        if change.before is not None:
                            _mkdirs(change.path.parent, created)
                        _apply_change(change, restore=True)
                    except BaseException as recovery_error:
                        recovery_errors.append(str(recovery_error))
                if recovery_errors:
                    raise RuntimeError(f"Transaction failed and automatic undo was incomplete. Preserve {journal_path} and run --rollback {journal['revision']}. Errors: {'; '.join(recovery_errors)}") from error
                if rollback:
                    journal.clear()
                    journal.update(original_journal)
                    _atomic_write(journal_path, _json(journal))
                else:
                    journal_path.unlink(missing_ok=True)
                raise RuntimeError(f"Transaction failed; all applied file changes were undone: {error}") from error
    finally:
        if not succeeded:
            _prune_empty(created)


def _show_plan(layout: Layout, changes: list[Change], dry_run: bool, action: str) -> None:
    print(f"Codex {action}: {layout.config}")
    for change in changes:
        verb = "ADD" if change.before is None else "REMOVE" if change.after is None else "UPDATE"
        if dry_run:
            print(f"  {verb:6} {change.path}")
    if dry_run:
        print(f"Dry run: {len(changes)} planned file changes; no files or directories written.")


def install_codex(repo: Path, skills: list[Path], *, codex_home: Path, skills_dir: Path,
                  project_root: Path | None = None, codex_profile: str | None = None,
                  include_clangd: bool = True, node_command: str = "node", clangd_bin: str | None = None,
                  openarcanum_root: Path | None = None, sbgame_root: Path | None = None,
                  opennox_root: Path | None = None, dry_run: bool = False) -> dict:
    """Plan/apply a copied Codex bundle; refuse collisions and managed drift."""
    repo = repo.expanduser().resolve()
    skills_dir = _absolute(skills_dir)
    project_root = _absolute(project_root) if project_root is not None else None
    layout = _layout(codex_home, project_root, codex_profile)
    _safe_path(skills_dir)
    _ensure_disjoint(repo, skills_dir, layout)
    manifest = _load_manifest(layout, skills_dir)
    pending = _pending(layout)
    if pending:
        raise ValueError(f"An interrupted transaction needs rollback first: --rollback {pending[-1][1]['revision']}")
    if not skills:
        raise ValueError("No matching skills found. Use a complete checkout and a nonempty skill profile.")
    node_command = _command(node_command, "--node-command")
    if clangd_bin is not None:
        clangd_bin = _command(clangd_bin, "--clangd-bin")
    desired: dict[Path, Snapshot] = {}
    names = []
    for source in sorted(skills):
        source = source.expanduser().absolute()
        if (not source.is_relative_to(repo / "skills") or source.parent != repo / "skills"
                or not _NAME.fullmatch(source.name) or not (source / "SKILL.md").is_file()):
            raise ValueError(f"Invalid bundled skill source: {source}")
        names.append(source.name)
        target = skills_dir / source.name
        _safe_path(target)
        if (manifest is None or source.name not in manifest["skill_names"]) and target.exists():
            raise ValueError(f"Unmanaged skill directory collision: {target}. Move it aside or choose a separate destination; it will not be overwritten.")
        desired.update(_sources(source, target))
    if len(set(names)) != len(names):
        raise ValueError("Duplicate bundled skill directories.")
    desired.update(_sources(repo / "mcp" / "memory", layout.bundle / "mcp" / "memory"))
    if include_clangd:
        desired.update(_sources(repo / "mcp" / "clangd", layout.bundle / "mcp" / "clangd"))
    desired.update(_sources(repo / "licenses", layout.bundle / "licenses"))
    license_path = repo / "LICENSE"
    if not license_path.is_file() or license_path.is_symlink():
        raise ValueError(f"Bundled license missing or symlinked: {license_path}")
    desired[layout.bundle / "LICENSE"] = Snapshot(license_path.read_bytes(), 0o644)
    # Keep memory/lib/*.js CommonJS even within a parent type=module project.
    desired[layout.bundle / "package.json"] = Snapshot(_json({"private": True, "type": "commonjs"}), 0o644)
    for required in (layout.bundle / "mcp" / "memory" / "memory-mcp.mjs",
                     *((layout.bundle / "mcp" / "clangd" / "clangd-mcp.mjs",) if include_clangd else ())):
        if required not in desired:
            raise ValueError(f"Bundled MCP entry point missing: {required.name}")
    if manifest is None and layout.bundle.exists() and any(layout.bundle.iterdir()):
        raise ValueError(f"Unmanaged bundle already exists: {layout.bundle}. Move it aside before installing.")
    servers = _server_settings(layout, node_command, project_root, include_clangd, clangd_bin, {
        "openarcanum-oracle": (openarcanum_root, "scripts/oracle/oracle-mcp-server.mts"),
        "sbgame-oracle": (sbgame_root, "tools/oracle-mcp/server.mjs"),
        "opennox-re": (opennox_root, "tools/nox-re-mcp/server.mjs"),
    })
    if openarcanum_root is not None:
        oa_root = openarcanum_root.expanduser().resolve()
        playtest_script = oa_root / "scripts" / "playtest" / "playtest-mcp-server.mts"
        if playtest_script.is_file():
            with_tmp = oa_root / "scripts" / "with-local-tmp.mts"
            playtest_args = (
                [str(with_tmp), node_command, str(playtest_script)]
                if with_tmp.is_file()
                else [str(playtest_script)]
            )
            servers["openarcanum-playtest"] = {
                "command": node_command,
                "args": playtest_args,
                "cwd": str(oa_root),
            }
    if opennox_root is not None:
        nox_root = opennox_root.expanduser().resolve()
        playtest_script = nox_root / "tools" / "opennox-playtest-mcp" / "server.mjs"
        if playtest_script.is_file():
            with_tmp = nox_root / "tools" / "with-project-tmp.mjs"
            playtest_args = (
                [str(with_tmp), node_command, str(playtest_script)]
                if with_tmp.is_file()
                else [str(playtest_script)]
            )
            servers["opennox-playtest"] = {
                "command": node_command,
                "args": playtest_args,
                "cwd": str(nox_root),
            }
    _check_inherited(codex_home, layout, set(servers))
    block = _render_servers(servers)
    config_change = _configuration(layout, manifest, block)
    old_files = manifest["files"] if manifest else {}
    changes = []
    for path in sorted(set(desired) | {Path(p) for p in old_files}):
        before = _snapshot(path)
        if str(path) in old_files:
            record = old_files[str(path)]
            if before is None or _hash(before.data) != record["sha256"] or before.mode != record["mode"]:
                raise ValueError(f"Managed file drift: {path}. Restore the installed version or preserve your edit elsewhere before updating.")
        elif before is not None:
            raise ValueError(f"Unmanaged file collision: {path}. It will not be overwritten.")
        after = desired.get(path)
        if not _same(before, after):
            changes.append(Change(path, before, after))
    wanted_dirs = _file_parents(desired, layout, skills_dir)
    old_dirs = {Path(p) for p in manifest["directories"]} if manifest else set()
    managed_dirs = (old_dirs & wanted_dirs) | {p for p in wanted_dirs if not p.exists()}
    new_manifest = {
        "schema": SCHEMA, "config_path": str(layout.config), "skills_dir": str(skills_dir),
        "bundle_dir": str(layout.bundle), "skill_names": names, "config_block": block,
        "files": {str(path): {"sha256": _hash(data.data), "mode": data.mode}
                  for path, data in sorted(desired.items())},
        "directories": [str(p) for p in sorted(managed_dirs)],
        "history": list(manifest["history"]) if manifest else [],
    }
    if not _same(config_change.before, config_change.after):
        changes.append(config_change)
    metadata_changed = new_manifest != manifest
    if not changes and not metadata_changed:
        _show_plan(layout, [], dry_run, "install")
        print("Already up to date; no files written.")
        return {"changed": False, "dry_run": dry_run, "revision": None,
                "config": layout.config, "skills_dir": skills_dir}
    revision = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ-") + uuid.uuid4().hex[:12]
    new_manifest["history"].append(revision)
    changes.append(Change(layout.manifest, _snapshot(layout.manifest), Snapshot(_json(new_manifest), 0o600), "manifest"))
    _show_plan(layout, changes, dry_run, "install")
    print(f"Skills: {len(names)} copied; MCPs: {', '.join(servers)}")
    if not dry_run:
        journal = {"schema": SCHEMA, "revision": revision, "config_path": str(layout.config),
                   "skills_dir": str(skills_dir), "skill_names": sorted(set(names) | set(manifest["skill_names"] if manifest else [])),
                   "changes": [_change_record(change) for change in changes]}
        _execute(layout, changes, journal, layout.backups / f"{revision}.json", prune=old_dirs - wanted_dirs)
        print(f"Installed {len(changes)} changed files. Rollback revision: {revision}")
    return {"changed": True, "dry_run": dry_run, "revision": None if dry_run else revision,
            "config": layout.config, "skills_dir": skills_dir, "changes": len(changes)}


def _rollback_config(change: Change, current: Snapshot | None, layout: Layout,
                     allow_before: bool) -> Snapshot | None:
    if _same(current, change.after):
        return change.before
    if allow_before and _same(current, change.before):
        return current
    if current is None or change.after is None:
        raise ValueError(f"Configuration changed after installation: {layout.config}")
    text = _text(current, layout.config)
    _, span = _managed_tables(text, layout.config)
    after_text = _text(change.after, layout.config)
    _, after_span = _managed_tables(after_text, layout.config)
    if not span or not after_span or text[span[0]:span[1]] != after_text[after_span[0]:after_span[1]]:
        raise ValueError(f"Managed MCP configuration drift prevents rollback: {layout.config}")
    before_text = _text(change.before, layout.config)
    _, before_span = _managed_tables(before_text, layout.config)
    block = before_text[before_span[0]:before_span[1]] if before_span else ""
    updated = text[:span[0]] + block + text[span[1]:]
    _managed_tables(updated, layout.config)
    return Snapshot(updated.encode("utf-8"), current.mode)


def _journal_changes(rows, layout: Layout, skills_dir: Path, names: list[str]) -> list[Change]:
    if not isinstance(rows, list):
        raise ValueError("Rollback journal has no valid change list.")
    result, seen = [], set()
    for row in rows:
        if not isinstance(row, dict) or not isinstance(row.get("path"), str):
            raise ValueError("Invalid change in rollback journal.")
        path = _absolute(Path(row["path"]))
        kind = row.get("kind", "file")
        if str(path) != row["path"]:
            raise ValueError(f"Non-canonical path in rollback journal: {row['path']}")
        if kind == "config" and path == layout.config:
            pass
        elif kind == "manifest" and path == layout.manifest:
            pass
        elif kind == "file":
            _owned_path(row["path"], layout, skills_dir, names)
        else:
            raise ValueError(f"Invalid path or change type in rollback journal: {path}")
        if path in seen:
            raise ValueError("Duplicate path in rollback journal.")
        seen.add(path)
        result.append(Change(path, Snapshot.from_record(row.get("before")),
                             Snapshot.from_record(row.get("after")), kind))
    return result


def rollback_codex(codex_home: Path, *, project_root: Path | None = None,
                   codex_profile: str | None = None, revision: str = "latest", dry_run: bool = False) -> dict:
    """Undo the latest install/update, preserving edits outside our TOML block."""
    layout = _layout(codex_home, project_root, codex_profile)
    manifest = _load_manifest(layout)
    pending = _pending(layout)
    if revision == "latest":
        if pending:
            if len(pending) != 1:
                raise ValueError("Multiple interrupted transactions found; choose a specific rollback revision.")
            revision = pending[0][1]["revision"]
        elif manifest and manifest["history"]:
            revision = manifest["history"][-1]
        else:
            raise ValueError("No installed Codex transaction is available to roll back.")
    if not isinstance(revision, str) or not _REVISION.fullmatch(revision):
        raise ValueError("Invalid rollback revision. Use the revision printed by the installer, or latest.")
    journal_path = layout.backups / f"{revision}.json"
    journal = _load_json(journal_path)
    if journal is None or journal.get("revision") != revision or journal.get("config_path") != str(layout.config):
        raise ValueError(f"Rollback revision does not belong to this configuration: {revision}")
    status = journal.get("status")
    if status not in ("prepared", "rolling_back", "committed"):
        raise ValueError(f"Revision {revision} has already been rolled back or has invalid state.")
    if status == "committed" and (not manifest or not manifest["history"] or manifest["history"][-1] != revision):
        raise ValueError("Rollback must follow newest-first order; use --rollback latest.")
    if pending and any(item[1]["revision"] != revision for item in pending):
        raise ValueError("Resolve the interrupted transaction before rolling back older revisions.")
    if not isinstance(journal.get("skills_dir"), str):
        raise ValueError("Invalid skills destination in rollback journal.")
    skills_dir = _absolute(Path(journal["skills_dir"]))
    if str(skills_dir) != journal["skills_dir"]:
        raise ValueError("Non-canonical skills destination in rollback journal.")
    names = journal.get("skill_names")
    if not isinstance(names, list) or any(not isinstance(n, str) or not _NAME.fullmatch(n) for n in names):
        raise ValueError("Invalid owned skill names in rollback journal.")
    changes = []
    resuming_rollback = status == "rolling_back" and "rollback_changes" in journal
    original_changes = _journal_changes(journal.get("changes"), layout, skills_dir, names)
    if not original_changes or not any(c.path == layout.manifest for c in original_changes):
        raise ValueError("Rollback journal has no valid changes.")
    originals = {c.path: c for c in original_changes}
    planned_changes = (_journal_changes(journal.get("rollback_changes"), layout, skills_dir, names)
                       if resuming_rollback else original_changes)
    for entry in planned_changes:
        path, kind = entry.path, entry.kind
        if path not in originals or originals[path].kind != kind:
            raise ValueError(f"Saved reverse plan contains an unexpected path: {path}")
        # A saved reverse plan already names the rollback target as 'after'.
        # Adapt it to the same installed/previous comparison used below.
        installed = Change(path, entry.after, entry.before, kind) if resuming_rollback else entry
        current = _snapshot(path)
        if kind == "config":
            after = _rollback_config(installed, current, layout, status != "committed")
        elif _same(current, installed.after):
            after = installed.before
        elif status != "committed" and _same(current, installed.before):
            after = current
        else:
            raise ValueError(f"Managed file changed after installation; rollback would overwrite it: {path}")
        if not _same(current, after):
            changes.append(Change(path, current, after, kind))
    created_dirs = set()
    for raw in journal.get("created_dirs", []):
        path = _absolute(Path(raw))
        # Only prune empty directories that are ancestors of recorded targets
        # or of the private journal; never accept arbitrary journal paths.
        if str(path) != raw or not any(p.is_relative_to(path) and p != path for p in (*originals, journal_path)):
            raise ValueError(f"Invalid created directory in rollback journal: {raw}")
        _safe_path(path)
        created_dirs.add(path)
    _show_plan(layout, changes, dry_run, "rollback")
    if not dry_run:
        _execute(layout, changes, journal, journal_path, rollback=True, prune=created_dirs)
        print(f"Rolled back revision {revision}. Private backup retained at {journal_path}")
    return {"changed": bool(changes), "dry_run": dry_run, "revision": revision,
            "config": layout.config, "skills_dir": skills_dir, "changes": len(changes)}
