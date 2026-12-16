"""Offline installer tests. Every subprocess uses a disposable home and Codex home.

Run from the checkout with:
    python3 -B -m unittest discover -s tests -v

These tests never invoke Codex, an MCP server, a package manager, or the network.
"""

from __future__ import annotations

import importlib
from contextlib import redirect_stdout
import io
import json
import os
from pathlib import Path
import shutil
import stat
import subprocess
import sys
import tempfile
import tomllib
import unittest
from unittest import mock


REPO = Path(__file__).resolve().parents[1]
INSTALLER = REPO / "install.py"
sys.path.insert(0, str(REPO))

CORE_GAME_SKILLS = {
    "ai-behavior-trees-utility-ai", "cpp-fuzzing-sanitizers",
    "electron-game-runtime", "game-architecture-review", "game-playtest",
    "game-ui-frontend", "performance-optimization", "save-systems",
    "ssd-storage-conservation", "typescript-realtime-performance",
    "web-game-foundations", "webgpu-webgl-vulkan-optimization",
}
TES3MP_SKILLS = {
    "mwnet-release-validation", "mwnet-lua-sol2-api", "mwnet-net-protocol-sync",
}
ENGINE_SKILLS = {
    "tes3mp": TES3MP_SKILLS,
    "sbgame": {
        "sbgame-microprofiler", "sbgame-playtest", "sbgame-reimplementation",
        "sbgame-renderer-profiling",
    },
    "opennox": {
        "nox-reimplementation", "opennox-live-playtest", "opennox-microprofiler",
        "opennox-smoke-verify", "opennox-renderer-diagnostics", "opennox-release-qualification",
    },
    "uniginex": {"heavenbench-verify"},
}

EXISTING_CONFIG = b'''# Keep my comments, spacing, and choice of model.\r
model = "a-user-selected-model" # an inline comment\r
approval_policy = "on-request"\r
\r
[model_providers.my_provider]\r
name = "Existing provider"\r
base_url = "https://example.invalid/v1"\r
env_key = "MY_PROVIDER_TOKEN"\r
\r
[projects."/some/other/project"]\r
trust_level = "untrusted"\r
\r
[mcp_servers.existing]\r
command = "existing-server"\r
args = ["--keep-me"]\r
startup_timeout_sec = 37\r
\r
[mcp_servers.existing.env]\r
MY_SETTING = "leave this exactly as it is"\r
'''


def tree_snapshot(root: Path, *, mtimes: bool = True) -> dict:
    """Record bytes, modes and file mtimes without following symlinks."""
    result = {}
    if not root.exists():
        return result
    for path in sorted(root.rglob("*")):
        relative = path.relative_to(root).as_posix()
        info = path.lstat()
        mode = stat.S_IMODE(info.st_mode)
        if path.is_symlink():
            result[relative] = ("link", os.readlink(path), mode)
        elif path.is_file():
            result[relative] = ("file", path.read_bytes(), mode,
                                info.st_mtime_ns if mtimes else None)
        else:
            result[relative] = ("directory", mode)
    return result


def skill_names(directory: Path) -> set[str]:
    return {path.parent.name for path in directory.glob("*/SKILL.md")}


class CodexInstallerTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temporary = tempfile.TemporaryDirectory(prefix="game-dev-codex-test-")
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name)
        self.home = self.root / "disposable-home"
        self.codex_home = self.root / "custom-codex-home"
        self.skills = self.home / ".agents" / "skills"
        self.config = self.codex_home / "config.toml"
        self.env = os.environ.copy()
        self.env.update({
            "HOME": str(self.home),
            "USERPROFILE": str(self.home),
            "CODEX_HOME": str(self.codex_home),
            "XDG_CONFIG_HOME": str(self.home / ".config"),
            "XDG_CACHE_HOME": str(self.home / ".cache"),
            "XDG_STATE_HOME": str(self.home / ".local" / "state"),
            "PYTHONDONTWRITEBYTECODE": "1",
        })
        for key in list(self.env):
            if key.startswith(("ECC_MEMORY_", "CLANGD_")):
                self.env.pop(key)

    def cli(self, *args: object, ok: bool | None = True, installer: Path = INSTALLER):
        result = subprocess.run(
            [sys.executable, "-B", str(installer), *(str(arg) for arg in args)],
            cwd=self.root, env=self.env, text=True, capture_output=True, timeout=30,
        )
        if ok is True:
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        elif ok is False:
            self.assertNotEqual(result.returncode, 0, result.stdout + result.stderr)
        return result

    def install(self, *args: object, **kwargs):
        return self.cli("--install-codex", *args, **kwargs)

    def write_config(self, content: bytes = EXISTING_CONFIG) -> None:
        self.config.parent.mkdir(parents=True, exist_ok=True)
        self.config.write_bytes(content)

    def config_data(self, path: Path | None = None):
        return tomllib.loads((path or self.config).read_text(encoding="utf-8"))

    def runtime_path(self, name: str, config: Path | None = None) -> Path:
        return Path(self.config_data(config)["mcp_servers"][name]["args"][0])

    def test_fresh_dry_run_writes_nothing(self):
        before = tree_snapshot(self.root)
        result = self.install("--profile", "core", "--dry-run")
        self.assertEqual(tree_snapshot(self.root), before)
        self.assertIn(str(self.config), result.stdout)
        self.assertFalse(self.home.exists())
        self.assertFalse(self.codex_home.exists())

    def test_existing_dry_run_writes_nothing(self):
        self.write_config()
        (self.codex_home / "auth.json").write_text("private-test-sentinel\n")
        before = tree_snapshot(self.root)
        self.install("--profile", "core", "--dry-run")
        self.assertEqual(tree_snapshot(self.root), before)

    def test_preview_does_not_print_unrelated_configuration_values(self):
        sentinel = "test-secret-that-must-not-appear-in-the-plan"
        self.write_config(EXISTING_CONFIG + f'PRIVATE_TOKEN = "{sentinel}"\n'.encode())
        result = self.install("--profile", "core", "--dry-run")
        self.assertNotIn(sentinel, result.stdout + result.stderr)

    def test_normal_dry_run_does_not_create_source_bytecode(self):
        checkout = self.root / "checkout-for-normal-python"
        shutil.copytree(REPO, checkout, ignore=shutil.ignore_patterns(
            ".git", "__pycache__", "tests", "docs"))
        env = self.env.copy()
        env.pop("PYTHONDONTWRITEBYTECODE", None)
        before = tree_snapshot(self.root)
        result = subprocess.run(
            [sys.executable, str(checkout / "install.py"),
             "--install-codex", "--profile", "core", "--dry-run"],
            cwd=self.root, env=env, text=True, capture_output=True, timeout=30,
        )
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertEqual(tree_snapshot(self.root), before)

    @unittest.skipIf(os.name == "nt", "POSIX permissions")
    def test_config_modes_are_preserved_and_journals_are_private(self):
        self.write_config()
        self.config.chmod(0o640)
        self.install("--profile", "core")
        self.assertEqual(stat.S_IMODE(self.config.stat().st_mode), 0o640)
        private_files = list(self.codex_home.glob("ai-game-dev-skills/*/backups/*.json"))
        private_files += list(self.codex_home.glob("ai-game-dev-skills/*/manifest.json"))
        self.assertGreaterEqual(len(private_files), 2)
        for path in private_files:
            with self.subTest(path=path.name):
                self.assertEqual(stat.S_IMODE(path.stat().st_mode) & 0o077, 0)
        self.install("--rollback")
        self.assertEqual(stat.S_IMODE(self.config.stat().st_mode), 0o640)

    @unittest.skipIf(os.name == "nt", "POSIX permissions")
    def test_new_config_is_private(self):
        self.install("--profile", "core")
        self.assertEqual(stat.S_IMODE(self.config.stat().st_mode) & 0o077, 0)

    def test_global_locations_and_mcp_payload(self):
        self.install("--profile", "core")
        self.assertEqual(len(skill_names(self.skills)), 29)
        self.assertFalse((self.home / ".codex").exists())
        self.assertFalse((self.home / ".gemini").exists())
        self.assertFalse((self.codex_home / "skills").exists())
        self.assertFalse((self.codex_home / "AGENTS.md").exists())
        self.assertTrue(all(not path.is_symlink() for path in self.skills.rglob("*")))
        servers = self.config_data()["mcp_servers"]
        self.assertEqual(set(servers), {"cpp-clangd", "game-dev-memory"})
        for name in servers:
            self.assertEqual(servers[name]["command"], "node")
            runtime = self.runtime_path(name)
            self.assertTrue(runtime.is_file())
            self.assertTrue(runtime.is_relative_to(self.codex_home))
            self.assertFalse(runtime.is_relative_to(REPO))
            self.assertNotIn("cwd", servers[name])
        memory = servers["game-dev-memory"]
        self.assertEqual(memory["env"]["ECC_MEMORY_HARNESS"], "codex")
        self.assertTrue({"ECC_MEMORY_PROJECT_ROOT", "ECC_MEMORY_USER_ROOT"}
                        .issubset(memory["env_vars"]))
        self.assertIn("CLANGD_COMPILE_COMMANDS_DIR", servers["cpp-clangd"]["env_vars"])
        self.assertTrue((self.runtime_path("game-dev-memory").parent / "lib"
                         / "memory-vault.js").is_file())

    def test_explicit_codex_home_overrides_environment(self):
        alternate = self.root / "explicit-codex-home"
        self.install("--profile", "core", "--codex-home", alternate)
        self.assertTrue((alternate / "config.toml").is_file())
        self.assertFalse(self.codex_home.exists())
        self.assertEqual(len(skill_names(self.skills)), 29)

    def test_custom_skill_destination(self):
        destination = self.root / "explicit-skills"
        self.install("--profile", "core", "--dest", destination)
        self.assertEqual(len(skill_names(destination)), 29)
        self.assertFalse(self.skills.exists())

    def test_user_settings_are_preserved_byte_for_byte(self):
        self.write_config()
        auth = self.codex_home / "auth.json"
        auth.write_bytes(b'{"test_only":"do-not-read-or-write"}\n')
        auth_info = (auth.read_bytes(), auth.stat().st_mtime_ns)
        original = tomllib.loads(EXISTING_CONFIG.decode())
        self.install("--profile", "core")
        self.assertTrue(self.config.read_bytes().startswith(EXISTING_CONFIG))
        installed = self.config_data()
        for key in ("model", "approval_policy", "model_providers", "projects"):
            self.assertEqual(installed[key], original[key])
        self.assertEqual(installed["mcp_servers"]["existing"],
                         original["mcp_servers"]["existing"])
        self.assertEqual((auth.read_bytes(), auth.stat().st_mtime_ns), auth_info)

    def test_project_scope_never_changes_user_config_or_trust(self):
        self.write_config()
        user_before = tree_snapshot(self.codex_home)
        project = self.root / "My Game"
        project.mkdir()
        self.install("--codex-project", project, "--profile", "tes3mp")
        config = project / ".codex" / "config.toml"
        self.assertEqual(len(skill_names(project / ".agents" / "skills")), 32)
        self.assertEqual(tree_snapshot(self.codex_home), user_before)
        self.assertFalse(self.skills.exists())
        document = self.config_data(config)
        self.assertNotIn("projects", document)
        for server in document["mcp_servers"].values():
            self.assertEqual(Path(server["cwd"]), project)

    def test_named_profile_uses_separate_current_codex_config_file(self):
        self.write_config()
        before = self.config.read_bytes(), self.config.stat().st_mtime_ns
        self.install("--codex-profile", "game-dev_2", "--profile", "core")
        profile_config = self.codex_home / "game-dev_2.config.toml"
        self.assertTrue(profile_config.is_file())
        self.assertNotIn("profiles", self.config_data(profile_config))
        self.assertEqual(set(self.config_data(profile_config)["mcp_servers"]),
                         {"cpp-clangd", "game-dev-memory"})
        self.assertEqual((self.config.read_bytes(), self.config.stat().st_mtime_ns), before)

    def test_invalid_named_profiles_fail_before_writes(self):
        for profile in ("../escape", "nested/name", "has spaces", ".", ""):
            with self.subTest(profile=profile):
                before = tree_snapshot(self.root)
                self.install("--codex-profile", profile, ok=False)
                self.assertEqual(tree_snapshot(self.root), before)

    def test_engine_profiles_select_expected_skills(self):
        for profile, expected in ENGINE_SKILLS.items():
            with self.subTest(profile=profile):
                project = self.root / profile
                project.mkdir()
                self.install("--codex-project", project, "--profile", profile,
                             "--engine-only")
                self.assertEqual(skill_names(project / ".agents" / "skills"), expected)
        project = self.root / "openarcanum"
        project.mkdir()
        self.install("--codex-project", project, "--profile", "openarcanum",
                     "--engine-only")
        names = skill_names(project / ".agents" / "skills")
        self.assertEqual(len(names), 29)
        self.assertIn("arcanum-oracle-audit", names)
        self.assertIn("openarcanum-playtest-perfetto", names)
        self.assertIn("openarcanum-smoke-verify", names)
        self.assertEqual(sum(name.startswith("pixijs") for name in names), 26)

    def test_core_without_ecc_and_all_profile(self):
        self.install("--profile", "core", "--no-ecc")
        self.assertEqual(skill_names(self.skills), CORE_GAME_SKILLS)
        self.install("--profile", "all")
        self.assertEqual(len(skill_names(self.skills)), 72)

    def test_profile_update_prunes_only_owned_skills(self):
        custom = self.skills / "my-custom-skill" / "SKILL.md"
        custom.parent.mkdir(parents=True)
        custom.write_text("---\nname: my-custom-skill\n---\nLeave me alone.\n")
        custom_before = custom.read_bytes(), custom.stat().st_mtime_ns
        self.install("--profile", "all")
        self.install("--profile", "tes3mp", "--engine-only")
        self.assertEqual(skill_names(self.skills), TES3MP_SKILLS | {"my-custom-skill"})
        self.assertEqual((custom.read_bytes(), custom.stat().st_mtime_ns), custom_before)

    def test_profile_update_never_deletes_user_added_files_inside_owned_skill(self):
        self.install("--profile", "core")
        note = self.skills / "save-systems" / "MY-NOTES.md"
        note.write_text("User work added after the install.\n")
        before = tree_snapshot(self.root)
        result = self.install("--profile", "tes3mp", "--engine-only", ok=None)
        self.assertEqual(note.read_text(), "User work added after the install.\n")
        # A safe conflict is acceptable, but it must fail before any mutation.
        if result.returncode:
            self.assertEqual(tree_snapshot(self.root), before)

    def test_no_clangd_update_removes_only_managed_server(self):
        self.write_config()
        self.install("--profile", "core")
        clangd_runtime = self.runtime_path("cpp-clangd")
        self.install("--profile", "core", "--no-clangd")
        self.assertEqual(set(self.config_data()["mcp_servers"]),
                         {"existing", "game-dev-memory"})
        self.assertTrue(self.config.read_bytes().startswith(EXISTING_CONFIG))
        self.assertFalse(clangd_runtime.exists())

    def test_repeated_install_is_byte_and_mtime_idempotent(self):
        self.write_config()
        self.install("--profile", "core")
        before = tree_snapshot(self.root)
        self.install("--profile", "core")
        self.assertEqual(tree_snapshot(self.root), before)

    def test_malformed_toml_fails_before_writes(self):
        self.write_config(b'model = ["unterminated"\n')
        before = tree_snapshot(self.root)
        self.install("--profile", "core", ok=False)
        self.assertEqual(tree_snapshot(self.root), before)

    def test_incomplete_or_duplicate_managed_markers_fail_before_writes(self):
        backend = importlib.import_module("codex_install")
        begin = backend.BEGIN_MARKER.encode() + b"\n"
        end = backend.END_MARKER.encode() + b"\n"
        for marker_text in (begin, end, begin + end + begin + end):
            with self.subTest(markers=marker_text):
                self.write_config(EXISTING_CONFIG + marker_text)
                before = tree_snapshot(self.root)
                self.install("--profile", "core", ok=False)
                self.assertEqual(tree_snapshot(self.root), before)

    def test_marker_text_inside_multiline_string_is_not_a_managed_block(self):
        backend = importlib.import_module("codex_install")
        content = (f'notes = """\n{backend.BEGIN_MARKER}\n'
                   '[mcp_servers.game-dev-memory]\ncommand = "user text"\n'
                   f'{backend.END_MARKER}\n"""\n').encode()
        self.write_config(content)
        self.install("--profile", "core")
        self.assertTrue(self.config.read_bytes().startswith(content))
        self.assertEqual(self.config_data()["notes"], tomllib.loads(content.decode())["notes"])
        self.assertEqual(self.config_data()["mcp_servers"]["game-dev-memory"]["command"], "node")

    def test_existing_server_collisions_are_never_overwritten(self):
        examples = (
            b'[mcp_servers.game-dev-memory]\ncommand = "my-memory"\n',
            b'[mcp_servers."cpp-clangd"]\ncommand = "my-clangd"\n',
            b'mcp_servers = { game-dev-memory = { command = "my-memory" } }\n',
        )
        for content in examples:
            with self.subTest(content=content):
                self.write_config(content)
                before = tree_snapshot(self.root)
                self.install("--profile", "core", ok=False)
                self.assertEqual(tree_snapshot(self.root), before)

    def test_unmanaged_skill_name_collision_is_not_adopted(self):
        target = self.skills / "save-systems" / "SKILL.md"
        target.parent.mkdir(parents=True)
        # Even identical content belongs to the user until explicitly managed.
        target.write_bytes((REPO / "skills" / "save-systems" / "SKILL.md").read_bytes())
        before = tree_snapshot(self.root)
        self.install("--profile", "core", ok=False)
        self.assertEqual(tree_snapshot(self.root), before)

    def test_managed_skill_edits_stop_update_before_any_write(self):
        self.install("--profile", "core")
        target = self.skills / "save-systems" / "SKILL.md"
        target.write_bytes(target.read_bytes() + b"\nA local customization.\n")
        before = tree_snapshot(self.root)
        self.install("--profile", "all", ok=False)
        self.assertEqual(tree_snapshot(self.root), before)

    def test_managed_runtime_edits_stop_update_before_any_write(self):
        self.install("--profile", "core")
        target = self.runtime_path("cpp-clangd")
        target.write_bytes(target.read_bytes() + b"\n// Local customization.\n")
        before = tree_snapshot(self.root)
        self.install("--profile", "core", "--no-clangd", ok=False)
        self.assertEqual(tree_snapshot(self.root), before)

    def test_managed_mcp_edits_stop_update_before_any_write(self):
        self.install("--profile", "core")
        text = self.config.read_text(encoding="utf-8")
        self.config.write_text(text.replace('"codex"', '"my-custom-harness"'), encoding="utf-8")
        before = tree_snapshot(self.root)
        self.install("--profile", "all", ok=False)
        self.assertEqual(tree_snapshot(self.root), before)

    def test_unrelated_settings_added_later_survive_update(self):
        self.install("--profile", "core")
        prefix = b'# Another program added this.\nmodel = "my-later-model"\n\n'
        self.config.write_bytes(prefix + self.config.read_bytes())
        self.install("--profile", "core", "--no-clangd")
        self.assertTrue(self.config.read_bytes().startswith(prefix))
        self.assertEqual(self.config_data()["model"], "my-later-model")

    def test_paths_with_spaces_quotes_and_unicode_are_valid_toml(self):
        target = self.root / 'Gabe\'s "česká hra"'
        target.mkdir()
        node = '/a path/with "quotes"/node'
        clangd = '/different path/with "quotes"/clangd'
        self.install("--codex-project", target, "--profile", "core",
                     "--node-command", node, "--clangd-bin", clangd)
        config = target / ".codex" / "config.toml"
        servers = self.config_data(config)["mcp_servers"]
        for name, server in servers.items():
            self.assertEqual(server["command"], node)
            self.assertTrue(Path(server["args"][0]).is_file())
            self.assertEqual(Path(server["cwd"]), target)
        self.assertEqual(servers["cpp-clangd"]["env"]["CLANGD_BIN"], clangd)

    def test_installed_payload_survives_source_checkout_removal(self):
        checkout = self.root / "throwaway-checkout"
        shutil.copytree(REPO, checkout, ignore=shutil.ignore_patterns(
            ".git", "__pycache__", "tests", "docs"))
        self.install("--profile", "core", installer=checkout / "install.py")
        paths = {name: self.runtime_path(name)
                 for name in ("game-dev-memory", "cpp-clangd")}
        contents = {name: path.read_bytes() for name, path in paths.items()}
        shutil.rmtree(checkout)
        for name, path in paths.items():
            self.assertEqual(path.read_bytes(), contents[name])
        self.assertTrue((paths["game-dev-memory"].parent / "lib" / "memory-vault.js").is_file())
        self.assertTrue((self.skills / "save-systems" / "SKILL.md").is_file())

    def test_source_update_replaces_owned_files_and_removes_stale_references(self):
        checkout = self.root / "updatable-checkout"
        shutil.copytree(REPO, checkout, ignore=shutil.ignore_patterns(
            ".git", "__pycache__", "tests", "docs"))
        self.install("--profile", "core", installer=checkout / "install.py")
        runtime = self.runtime_path("cpp-clangd")
        original_runtime = runtime.read_bytes()
        installed_skill = self.skills / "save-systems" / "SKILL.md"
        original_skill = installed_skill.read_bytes()
        reference = Path("skills/save-systems/references/versioning-and-migration.md")
        installed_reference = self.skills / reference.relative_to("skills")
        original_reference = installed_reference.read_bytes()
        new_skill = original_skill + b"\nAn upstream skill improvement.\n"
        new_runtime = original_runtime + b"\n// An upstream runtime improvement.\n"
        (checkout / "skills" / "save-systems" / "SKILL.md").write_bytes(new_skill)
        (checkout / "mcp" / "clangd" / "clangd-mcp.mjs").write_bytes(new_runtime)
        (checkout / reference).unlink()
        self.install("--profile", "core", installer=checkout / "install.py")
        self.assertEqual(installed_skill.read_bytes(), new_skill)
        self.assertEqual(runtime.read_bytes(), new_runtime)
        self.assertFalse(installed_reference.exists())
        self.install("--rollback", installer=checkout / "install.py")
        self.assertEqual(installed_skill.read_bytes(), original_skill)
        self.assertEqual(runtime.read_bytes(), original_runtime)
        self.assertEqual(installed_reference.read_bytes(), original_reference)

    def test_optional_project_servers_keep_their_argv(self):
        definitions = (
            ("openarcanum", "scripts/oracle/oracle-mcp-server.mts", "openarcanum-oracle"),
            ("sbgame", "tools/oracle-mcp/server.mjs", "sbgame-oracle"),
            ("opennox", "tools/nox-re-mcp/server.mjs", "opennox-re"),
        )
        args = []
        for profile, relative, _ in definitions:
            root = self.root / (profile + " project")
            server = root / relative
            server.parent.mkdir(parents=True)
            server.write_text("// A test fixture, never executed.\n")
            args.extend((f"--{profile}-root", root))
        self.install("--profile", "core", *args)
        servers = self.config_data()["mcp_servers"]
        for profile, relative, name in definitions:
            self.assertEqual(servers[name]["args"], [str(self.root / (profile + " project") / relative)])
        self.assertNotIn("openarcanum-playtest", servers)
        self.assertNotIn("opennox-playtest", servers)
        oa_root = self.root / "openarcanum project"
        oa_with_tmp = oa_root / "scripts" / "with-local-tmp.mts"
        oa_playtest_srv = oa_root / "scripts" / "playtest" / "playtest-mcp-server.mts"
        oa_playtest_srv.parent.mkdir(parents=True, exist_ok=True)
        oa_with_tmp.write_text("// local tmp launcher fixture\n")
        oa_playtest_srv.write_text("// openarcanum playtest mcp fixture\n")
        nox_root = self.root / "opennox project"
        with_tmp = nox_root / "tools" / "with-project-tmp.mjs"
        playtest_srv = nox_root / "tools" / "opennox-playtest-mcp" / "server.mjs"
        playtest_srv.parent.mkdir(parents=True, exist_ok=True)
        with_tmp.write_text("// project tmp launcher fixture\n")
        playtest_srv.write_text("// playtest mcp fixture\n")
        self.install("--profile", "core", *args)
        servers = self.config_data()["mcp_servers"]
        self.assertEqual(servers["openarcanum-playtest"]["args"], [str(oa_with_tmp), "node", str(oa_playtest_srv)])
        self.assertEqual(servers["opennox-playtest"]["args"], [str(with_tmp), "node", str(playtest_srv)])

    def test_missing_optional_server_fails_before_writes(self):
        missing = self.root / "missing-oracle"
        before = tree_snapshot(self.root)
        self.install("--profile", "core", "--openarcanum-root", missing, ok=False)
        self.assertEqual(tree_snapshot(self.root), before)

    def test_rollback_restores_preexisting_config_exactly(self):
        # No final newline deliberately exercises a different append boundary.
        original = b'# untouched formatting\nmodel = "my-model"'
        self.write_config(original)
        self.install("--profile", "core")
        memory = self.runtime_path("game-dev-memory")
        self.install("--rollback")
        self.assertEqual(self.config.read_bytes(), original)
        self.assertEqual(skill_names(self.skills), set())
        self.assertFalse(memory.exists())

    def test_rollback_preserves_later_changes_outside_the_managed_block(self):
        self.write_config()
        self.install("--profile", "core")
        later = self.config.read_bytes().replace(b"a-user-selected-model", b"a-later-user-model")
        addition = b'\n[mcp_servers.added_later]\ncommand = "keep-this-server"\n'
        self.config.write_bytes(later + addition)
        self.install("--rollback")
        restored = self.config_data()
        self.assertEqual(restored["model"], "a-later-user-model")
        self.assertEqual(set(restored["mcp_servers"]), {"existing", "added_later"})
        self.assertTrue(self.config.read_bytes().startswith(
            EXISTING_CONFIG.replace(b"a-user-selected-model", b"a-later-user-model")))
        self.assertTrue(self.config.read_bytes().endswith(addition))

    def test_rollback_removes_new_config_and_skills(self):
        self.install("--profile", "core")
        self.install("--rollback")
        self.assertFalse(self.config.exists())
        self.assertEqual(skill_names(self.skills), set())
        self.assertFalse((self.home / ".gemini").exists())

    def test_rollback_latest_is_lifo(self):
        self.write_config()
        self.install("--profile", "core")
        first_config = self.config.read_bytes()
        first_skills = tree_snapshot(self.skills, mtimes=False)
        clangd = self.runtime_path("cpp-clangd")
        first_runtime = clangd.read_bytes()
        self.install("--profile", "tes3mp", "--engine-only", "--no-clangd")
        self.install("--rollback")
        self.assertEqual(self.config.read_bytes(), first_config)
        self.assertEqual(tree_snapshot(self.skills, mtimes=False), first_skills)
        self.assertEqual(clangd.read_bytes(), first_runtime)
        self.install("--rollback")
        self.assertEqual(self.config.read_bytes(), EXISTING_CONFIG)
        self.assertEqual(skill_names(self.skills), set())

    def test_rollback_dry_run_writes_nothing(self):
        self.install("--profile", "core")
        before = tree_snapshot(self.root)
        self.install("--rollback", "--dry-run")
        self.assertEqual(tree_snapshot(self.root), before)

    def test_rollback_without_history_is_read_only_failure(self):
        before = tree_snapshot(self.root)
        self.install("--rollback", ok=False)
        self.assertEqual(tree_snapshot(self.root), before)

    def test_explicit_revision_rollback_must_follow_history_order(self):
        backend = importlib.import_module("codex_install")
        installer = importlib.import_module("install")
        with mock.patch.dict(os.environ, self.env, clear=True), redirect_stdout(io.StringIO()):
            first = backend.install_codex(
                REPO, installer.selected_skills("core"),
                codex_home=self.codex_home, skills_dir=self.skills,
            )
            second = backend.install_codex(
                REPO, installer.selected_skills("core"),
                codex_home=self.codex_home, skills_dir=self.skills, include_clangd=False,
            )
        self.assertIsNotNone(first["revision"])
        self.assertNotEqual(first["revision"], second["revision"])
        before = tree_snapshot(self.root)
        self.install("--rollback", first["revision"], ok=False)
        self.assertEqual(tree_snapshot(self.root), before)
        self.install("--rollback", second["revision"])
        self.assertIn("cpp-clangd", self.config_data()["mcp_servers"])
        self.install("--rollback", first["revision"])
        self.assertFalse(self.config.exists())

    def test_rollback_refuses_modified_files_without_partial_restore(self):
        self.write_config()
        self.install("--profile", "core")
        skill = self.skills / "save-systems" / "SKILL.md"
        skill.write_bytes(skill.read_bytes() + b"\nKeep this new user work.\n")
        before = tree_snapshot(self.root)
        self.install("--rollback", ok=False)
        self.assertEqual(tree_snapshot(self.root), before)

    def test_failed_update_automatically_restores_prior_payload(self):
        self.write_config()
        self.install("--profile", "core")
        config_before = self.config.read_bytes()
        skills_before = tree_snapshot(self.skills, mtimes=False)
        memory = self.runtime_path("game-dev-memory")
        bundle_before = tree_snapshot(memory.parent.parent, mtimes=False)
        backend = importlib.import_module("codex_install")
        installer = importlib.import_module("install")
        original_apply = backend._apply_change
        calls = 0

        def fail_during_update(change, *, restore=False):
            nonlocal calls
            if not restore:
                calls += 1
                if calls == 3:
                    raise OSError("Injected disk failure during the update")
            return original_apply(change, restore=restore)

        with mock.patch.dict(os.environ, self.env, clear=True), redirect_stdout(io.StringIO()):
            with mock.patch.object(backend, "_apply_change", side_effect=fail_during_update):
                with self.assertRaises((OSError, RuntimeError, ValueError)):
                    backend.install_codex(
                        REPO, installer.selected_skills("all"),
                        codex_home=self.codex_home, skills_dir=self.skills,
                    )
        self.assertGreaterEqual(calls, 3, "The failure must happen after earlier file changes")
        self.assertEqual(self.config.read_bytes(), config_before)
        self.assertEqual(tree_snapshot(self.skills, mtimes=False), skills_before)
        self.assertEqual(tree_snapshot(memory.parent.parent, mtimes=False), bundle_before)
        # A failed transaction must not poison subsequent installs or ownership.
        self.install("--profile", "all")
        self.assertEqual(len(skill_names(self.skills)), 72)

    def test_interrupted_process_can_recover_from_its_prepared_journal(self):
        self.write_config()
        script = r'''
import os
from pathlib import Path
import sys
sys.path.insert(0, sys.argv[1])
import install
import codex_install
apply_change = codex_install._apply_change
count = 0
def interrupt(change, *, restore=False):
    global count
    apply_change(change, restore=restore)
    if not restore:
        count += 1
        if count == 3:
            os._exit(91)  # Simulate abrupt process death, bypassing finally.
codex_install._apply_change = interrupt
codex_install.install_codex(
    Path(sys.argv[1]), install.selected_skills("core"),
    codex_home=Path(sys.argv[2]), skills_dir=Path(sys.argv[3]),
)
'''
        result = subprocess.run(
            [sys.executable, "-B", "-c", script, str(REPO),
             str(self.codex_home), str(self.skills)],
            cwd=self.root, env=self.env, text=True, capture_output=True, timeout=30,
        )
        self.assertEqual(result.returncode, 91, result.stdout + result.stderr)
        lock = self.codex_home / "ai-game-dev-skills" / ".installer.lock"
        self.assertTrue(lock.is_file())
        # The child has exited; simulate the documented manual stale-lock cleanup.
        lock.unlink()
        before = tree_snapshot(self.root)
        failure = self.install("--profile", "core", ok=False)
        self.assertIn("rollback", failure.stderr)
        self.assertEqual(tree_snapshot(self.root), before)
        self.install("--rollback")
        self.assertEqual(self.config.read_bytes(), EXISTING_CONFIG)
        self.assertFalse((self.codex_home / "ai-game-dev-skills" / "default" / "manifest.json").exists())
        self.assertEqual(skill_names(self.skills), set())
        self.install("--profile", "core")
        self.assertEqual(len(skill_names(self.skills)), 29)

    def test_interrupted_rollback_resumes_with_later_unrelated_config_edits(self):
        self.write_config()
        self.install("--profile", "core")
        first_config = self.config.read_bytes()
        first_skills = tree_snapshot(self.skills, mtimes=False)
        clangd = self.runtime_path("cpp-clangd")
        first_clangd = clangd.read_bytes()
        self.install("--profile", "tes3mp", "--engine-only", "--no-clangd")
        addition = b'\n[mcp_servers.added_later]\ncommand = "keep-this-server"\n'
        later = self.config.read_bytes().replace(b"a-user-selected-model", b"a-later-user-model")
        self.config.write_bytes(later + addition)
        script = r'''
import os
from pathlib import Path
import sys
sys.path.insert(0, sys.argv[1])
import codex_install
apply_change = codex_install._apply_change
def interrupt(change, *, restore=False):
    apply_change(change, restore=restore)
    if not restore and change.kind == "config":
        os._exit(92)  # Config restored, but the history/status update has not run.
codex_install._apply_change = interrupt
codex_install.rollback_codex(Path(sys.argv[2]))
'''
        result = subprocess.run(
            [sys.executable, "-B", "-c", script, str(REPO), str(self.codex_home)],
            cwd=self.root, env=self.env, text=True, capture_output=True, timeout=30,
        )
        self.assertEqual(result.returncode, 92, result.stdout + result.stderr)
        interrupted = self.config_data()
        self.assertEqual(interrupted["model"], "a-later-user-model")
        self.assertIn("cpp-clangd", interrupted["mcp_servers"])
        lock = self.codex_home / "ai-game-dev-skills" / ".installer.lock"
        self.assertTrue(lock.is_file())
        lock.unlink()  # The child has demonstrably exited; only its temp lock is removed.
        self.install("--rollback")
        expected = first_config.replace(b"a-user-selected-model", b"a-later-user-model") + addition
        self.assertEqual(self.config.read_bytes(), expected)
        self.assertEqual(tree_snapshot(self.skills, mtimes=False), first_skills)
        self.assertEqual(clangd.read_bytes(), first_clangd)
        # Resuming must also restore the history so the previous install can be undone.
        self.install("--rollback")
        self.assertEqual(self.config_data()["model"], "a-later-user-model")
        self.assertEqual(set(self.config_data()["mcp_servers"]), {"existing", "added_later"})
        self.assertEqual(skill_names(self.skills), set())

    @unittest.skipUnless(hasattr(os, "symlink"), "requires symlink support")
    def test_symlink_config_is_not_followed(self):
        target = self.root / "unrelated.toml"
        target.write_text('model = "preserve-me"\n')
        self.config.parent.mkdir(parents=True)
        self.config.symlink_to(target)
        before = tree_snapshot(self.root)
        self.install("--profile", "core", ok=False)
        self.assertEqual(tree_snapshot(self.root), before)

    @unittest.skipUnless(hasattr(os, "symlink"), "requires symlink support")
    def test_symlink_skills_destination_is_not_followed(self):
        target = self.root / "unrelated-skills"
        target.mkdir()
        self.skills.parent.mkdir(parents=True)
        self.skills.symlink_to(target, target_is_directory=True)
        before = tree_snapshot(self.root)
        self.install("--profile", "core", ok=False)
        self.assertEqual(tree_snapshot(self.root), before)

    def test_cli_guards_fail_without_writes(self):
        combinations = (
            ("--dry-run",),
            ("--install-plugin", str(self.root / "plugin"), "--dry-run"),
            ("--install-codex", "--install-plugin"),
            ("--install-codex", "--overwrite"),
            ("--install-codex", "--replace-symlinks"),
            ("--install-codex", "--skip-existing"),
            ("--install-codex", "--git-exclude"),
            ("--install-codex", "--install-rule", str(self.root / "AGENTS.md")),
            ("--install-codex", "--codex-project", str(self.root), "--codex-profile", "game"),
            ("--install-codex", "--rollback", "--profile", "core"),
            ("--install-codex", "--rollback", "--no-clangd"),
        )
        for arguments in combinations:
            with self.subTest(arguments=arguments):
                before = tree_snapshot(self.root)
                self.cli(*arguments, ok=False)
                self.assertEqual(tree_snapshot(self.root), before)

    def test_copy_flag_is_accepted_for_codex(self):
        self.install("--profile", "core", "--copy")
        self.assertEqual(len(skill_names(self.skills)), 29)
        self.assertTrue(all(not path.is_symlink() for path in self.skills.rglob("*")))

    def test_legacy_antigravity_bundle_retains_its_configuration(self):
        plugin = self.root / "antigravity-plugin"
        self.cli("--install-plugin", plugin, "--profile", "core")
        self.assertEqual(len(skill_names(plugin / "skills")), 29)
        document = json.loads((plugin / "mcp_config.json").read_text())
        self.assertEqual(document["mcpServers"]["game-dev-memory"]["env"]
                         ["ECC_MEMORY_HARNESS"], "antigravity")
        self.assertIn("cpp-clangd", document["mcpServers"])
        self.assertTrue((plugin / "rules" / "AGENTS.md").is_file())
        self.assertFalse(self.codex_home.exists())
        self.assertFalse(self.skills.exists())

    @unittest.skipUnless(hasattr(os, "symlink"), "requires symlink support")
    def test_legacy_default_symlink_install_is_unchanged(self):
        destination = self.root / "legacy-skills"
        self.cli("--profile", "core", "--dest", destination)
        self.assertEqual(len(skill_names(destination)), 29)
        self.assertTrue((destination / "save-systems").is_symlink())
        self.assertEqual((destination / "save-systems").resolve(), REPO / "skills" / "save-systems")
        before = tree_snapshot(self.root)
        self.cli("--profile", "core", "--dest", destination)
        self.assertEqual(tree_snapshot(self.root), before)


if __name__ == "__main__":
    unittest.main()
