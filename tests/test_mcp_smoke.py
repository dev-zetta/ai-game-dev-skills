"""Offline integration checks for the installed Codex MCP bundle.

Run with ``python3 -m unittest discover -s tests -p 'test_mcp_smoke.py' -v``.
Node tests skip when Node 18+ is unavailable. Codex parser tests skip when the
CLI is unavailable (or predates the supported profile-file convention).
Every child gets a fresh HOME, CODEX_HOME, XDG directories, and working directory.
No package installation, network access, model call, or live registration occurs.
"""

from __future__ import annotations

from contextlib import suppress
import json
import os
from pathlib import Path
import queue
import re
import shutil
import subprocess
import sys
import tempfile
import threading
import tomllib
import unittest


REPO = Path(__file__).resolve().parents[1]
NODE = shutil.which("node")
CODEX = shutil.which("codex")
PROTOCOL_VERSION = "2025-11-25"


class StdioMcp:
    """Small newline-delimited JSON-RPC client with bounded waits."""

    def __init__(self, server: dict, env: dict[str, str], fallback_cwd: Path):
        child_env = dict(env)
        child_env.update(server.get("env", {}))
        self.errors = tempfile.TemporaryFile(dir=env["TMPDIR"])
        self.process = subprocess.Popen(
            [server["command"], *server.get("args", [])],
            cwd=server.get("cwd", str(fallback_cwd)),
            env=child_env,
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=self.errors,
            text=True,
            encoding="utf-8",
            bufsize=1,
        )
        self.lines: queue.Queue[str | None] = queue.Queue()
        self.next_id = 1
        self.reader = threading.Thread(target=self._read_stdout, daemon=True)
        self.reader.start()

    def _read_stdout(self):
        try:
            for line in self.process.stdout:
                self.lines.put(line)
        finally:
            self.lines.put(None)

    def _stderr(self) -> str:
        self.errors.seek(0)
        return self.errors.read().decode("utf-8", errors="replace")

    def send(self, message: dict):
        self.process.stdin.write(json.dumps(message) + "\n")
        self.process.stdin.flush()

    def notify(self, method: str, params: dict | None = None):
        self.send({"jsonrpc": "2.0", "method": method, "params": params or {}})

    def request(self, method: str, params: dict | None = None) -> dict:
        request_id = self.next_id
        self.next_id += 1
        self.send({
            "jsonrpc": "2.0", "id": request_id, "method": method,
            "params": params or {},
        })
        try:
            line = self.lines.get(timeout=15)
        except queue.Empty as error:
            raise AssertionError(f"MCP timed out on {method}: {self._stderr()}") from error
        if line is None:
            raise AssertionError(f"MCP exited on {method}: {self._stderr()}")
        response = json.loads(line)
        if response.get("id") != request_id or response.get("jsonrpc") != "2.0":
            raise AssertionError(f"Unexpected MCP response: {response!r}")
        return response

    def initialize(self) -> dict:
        response = self.request("initialize", {
            "protocolVersion": PROTOCOL_VERSION,
            "capabilities": {},
            "clientInfo": {"name": "isolated-codex-smoke", "version": "1.0"},
        })
        if "error" in response:
            raise AssertionError(response)
        self.notify("notifications/initialized")
        return response["result"]

    def tool(self, name: str, arguments: dict | None = None) -> dict:
        response = self.request("tools/call", {
            "name": name, "arguments": arguments or {},
            "_meta": {"progressToken": f"smoke-{self.next_id}"},
        })
        if "error" in response or response.get("result", {}).get("isError"):
            raise AssertionError(f"{name} failed: {response!r}")
        return json.loads(response["result"]["content"][0]["text"])

    def close(self):
        with suppress(BrokenPipeError, OSError):
            self.process.stdin.close()
        try:
            self.process.wait(timeout=3)
        except subprocess.TimeoutExpired:
            self.process.terminate()
            try:
                self.process.wait(timeout=3)
            except subprocess.TimeoutExpired:
                self.process.kill()
                self.process.wait(timeout=3)
        self.reader.join(timeout=3)
        self.process.stdout.close()
        self.errors.close()

    def __enter__(self):
        return self

    def __exit__(self, *_):
        self.close()


class IsolatedInstallTest(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory(prefix="ai-game-dev-mcp-")
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name).resolve()
        self.user_home = self.root / "isolated home"
        self.codex_home = self.root / "codex state"
        self.project = self.root / "game project with spaces"
        self.outside = self.root / "unrelated working directory"
        self.temp = self.root / "temporary files"
        for directory in (
            self.user_home, self.codex_home, self.project, self.outside, self.temp,
        ):
            directory.mkdir()
        # A local project boundary prevents discovery of an ancestor checkout.
        (self.project / ".git").mkdir()
        (self.outside / ".git").mkdir()
        # A realistic Electron/Node project must not reinterpret copied memory
        # lib/*.js as ESM. The installed bundle supplies its own package scope.
        (self.project / "package.json").write_text(
            '{"private": true, "type": "module"}\n', encoding="utf-8",
        )
        self.env = {
            "PATH": os.environ.get("PATH", os.defpath),
            "HOME": str(self.user_home),
            "USERPROFILE": str(self.user_home),
            "CODEX_HOME": str(self.codex_home),
            "XDG_CONFIG_HOME": str(self.root / "xdg config"),
            "XDG_DATA_HOME": str(self.root / "xdg data"),
            "XDG_CACHE_HOME": str(self.root / "xdg cache"),
            "XDG_STATE_HOME": str(self.root / "xdg state"),
            "TMPDIR": str(self.temp),
            "TMP": str(self.temp),
            "TEMP": str(self.temp),
            "PYTHONNOUSERSITE": "1",
            "PYTHONDONTWRITEBYTECODE": "1",
            "PYTHONUTF8": "1",
        }
        # These are process-launch plumbing on Windows, not user credentials.
        for name in ("SYSTEMROOT", "WINDIR", "COMSPEC", "PATHEXT"):
            if name in os.environ:
                self.env[name] = os.environ[name]

    def run_child(self, command: list[str], timeout: int = 30):
        result = subprocess.run(
            command, cwd=self.outside, env=self.env,
            text=True, encoding="utf-8", capture_output=True, timeout=timeout,
        )
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        return result

    def install(self, project: Path | None = None, profile: str | None = None) -> dict:
        command = [
            sys.executable, "-B", str(REPO / "install.py"),
            "--install-codex", "--profile", "core",
            "--codex-home", str(self.codex_home),
            "--node-command", NODE or "node",
        ]
        if project is not None:
            command.extend(["--codex-project", str(project)])
            config_file = project / ".codex" / "config.toml"
        elif profile is not None:
            command.extend(["--codex-profile", profile])
            config_file = self.codex_home / f"{profile}.config.toml"
        else:
            config_file = self.codex_home / "config.toml"
        self.run_child(command)
        return tomllib.loads(config_file.read_text(encoding="utf-8"))

    def assert_copied_runtime(self, server: dict, filename: str):
        self.assertEqual(server["cwd"], str(self.project))
        script = Path(server["args"][0])
        self.assertEqual(script.name, filename)
        self.assertTrue(script.is_relative_to(self.project / ".codex"))
        self.assertTrue(script.is_file())
        self.assertFalse(script.is_symlink())
        self.assertIn(" ", str(script), "Exercise argv handling for paths with spaces")


@unittest.skipUnless(NODE, "Node.js is not installed on PATH")
class InstalledMcpSmokeTests(IsolatedInstallTest):
    def setUp(self):
        super().setUp()
        version = self.run_child([NODE, "--version"]).stdout.strip()
        match = re.match(r"v(\d+)\.", version)
        if not match or int(match.group(1)) < 18:
            self.skipTest(f"Bundled MCPs require Node 18+, found {version}")

    def test_cpp_mcp_initializes_and_discovers_project_build_directory(self):
        build = self.project / "build"
        build.mkdir()
        source = self.project / "probe.cpp"
        source.write_text("int main() { return 0; }\n", encoding="utf-8")
        commands = build / "compile_commands.json"
        commands.write_text(json.dumps([{
            "directory": str(self.project), "file": str(source),
            "arguments": ["c++", "-c", str(source)],
        }]), encoding="utf-8")
        servers = self.install(project=self.project)["mcp_servers"]
        server = servers["cpp-clangd"]
        self.assert_copied_runtime(server, "clangd-mcp.mjs")
        with StdioMcp(server, self.env, self.outside) as client:
            initialized = client.initialize()
            self.assertEqual(initialized["protocolVersion"], PROTOCOL_VERSION)
            self.assertEqual(initialized["serverInfo"]["name"], "cpp-clangd")
            names = {tool["name"] for tool in client.request("tools/list")["result"]["tools"]}
            self.assertTrue({"cpp_status", "cpp_definition", "cpp_document_symbols"} <= names)
            status = client.tool("cpp_status")
            self.assertEqual(status["projectRoot"], str(self.project))
            self.assertEqual(status["compileCommandsPath"], str(commands))
            self.assertIsInstance(status["clangdFound"], bool)
            self.assertFalse(status["sessionRunning"])
        # cpp_status needs no native clangd installation or indexing session.
        self.assertFalse((self.outside / ".ecc").exists())

    def test_memory_mcp_persists_codex_identity_only_in_selected_project(self):
        config = self.install(project=self.project)
        server = config["mcp_servers"]["game-dev-memory"]
        self.assert_copied_runtime(server, "memory-mcp.mjs")
        body = "A temporary fixture for project memory isolation."
        with StdioMcp(server, self.env, self.outside) as client:
            initialized = client.initialize()
            self.assertEqual(initialized["protocolVersion"], PROTOCOL_VERSION)
            self.assertEqual(initialized["serverInfo"]["name"], "ecc-memory-vault")
            listed = client.request("tools/list", {"_meta": {}})
            names = {tool["name"] for tool in listed["result"]["tools"]}
            self.assertEqual(names, {"memory_save", "memory_search", "memory_read", "memory_doctor"})
            self.assertEqual(client.request("ping", {"_meta": {}})["result"], {})
            self.assertEqual(client.tool("memory_doctor")["memoryCount"], 0)
            saved = client.tool("memory_save", {
                "title": "Codex smoke fixture", "body": body,
                "scope": "project", "targetHarnesses": ["codex"],
            })["memory"]
            self.assertEqual(saved["sourceHarness"], "codex")
            self.assertEqual(saved["scope"], "project")
            memory_id = saved["id"]
            read = client.tool("memory_read", {"id": memory_id, "scope": "project"})
            self.assertEqual(read["memory"]["body"], body)
            found = client.tool("memory_search", {"query": "fixture", "scopes": ["project"]})
            self.assertEqual([item["memory"]["id"] for item in found["results"]], [memory_id])
            report = client.tool("memory_doctor")
            self.assertTrue(report["ok"])
            self.assertEqual(report["memoryCount"], 1)
            denied = client.request("tools/call", {
                "name": "memory_save",
                "arguments": {"title": "Must not be saved", "body": "User scope test.", "scope": "user"},
            })
            self.assertEqual(denied["error"]["code"], -32602)
        files = list((self.project / ".ecc" / "memory" / "project").rglob("*.md"))
        self.assertEqual(len(files), 1)
        self.assertIn(memory_id, files[0].read_text(encoding="utf-8"))
        self.assertFalse((self.user_home / ".ecc").exists())
        self.assertFalse((self.outside / ".ecc").exists())

        # A new process proves persistence; another project must not see it.
        with StdioMcp(server, self.env, self.outside) as client:
            client.initialize()
            self.assertEqual(client.tool("memory_read", {"id": memory_id})["memory"]["body"], body)
        second_project = self.root / "second game project"
        second_project.mkdir()
        (second_project / ".git").mkdir()
        second = self.install(project=second_project)["mcp_servers"]["game-dev-memory"]
        with StdioMcp(second, self.env, self.outside) as client:
            client.initialize()
            self.assertEqual(client.tool("memory_doctor")["memoryCount"], 0)
        self.assertFalse((self.user_home / ".ecc").exists())


@unittest.skipUnless(CODEX, "Codex CLI is not installed on PATH")
class CodexParserSmokeTests(IsolatedInstallTest):
    def setUp(self):
        super().setUp()
        version = self.run_child([CODEX, "--version"]).stdout.strip()
        match = re.search(r"(\d+)\.(\d+)\.(\d+)", version)
        if not match or tuple(map(int, match.groups())) < (0, 134, 0):
            self.skipTest(f"Current profile files require Codex 0.134.0+, found {version}")

    def list_servers(self, profile: str | None = None) -> dict:
        command = [CODEX]
        if profile is not None:
            command.extend(["--profile", profile])
        command.extend(["mcp", "list", "--json"])
        return {server["name"]: server for server in json.loads(self.run_child(command).stdout)}

    def test_codex_parses_installed_user_config_without_starting_servers(self):
        configured = self.install()["mcp_servers"]
        parsed = self.list_servers()
        self.assertEqual(set(parsed), {"cpp-clangd", "game-dev-memory"})
        for name, server in configured.items():
            self.assertEqual(parsed[name]["transport"]["type"], "stdio")
            self.assertEqual(parsed[name]["transport"]["command"], server["command"])
            self.assertEqual(parsed[name]["transport"]["args"], server["args"])
        self.assertEqual(parsed["game-dev-memory"]["transport"]["env"]["ECC_MEMORY_HARNESS"], "codex")
        self.assertFalse((self.user_home / ".ecc").exists())
        self.assertFalse((self.outside / ".ecc").exists())

    def test_codex_profile_layers_preserved_base_and_installed_servers(self):
        base = self.codex_home / "config.toml"
        original = (
            "# Existing server must survive profile installation.\n"
            "[mcp_servers.sentinel]\n"
            f"command = {json.dumps(str(self.root / 'never launched sentinel'))}\n"
        )
        base.write_text(original, encoding="utf-8")
        self.install(profile="smoke-project")
        self.assertEqual(base.read_text(encoding="utf-8"), original)
        self.assertEqual(set(self.list_servers()), {"sentinel"})
        parsed = self.list_servers(profile="smoke-project")
        self.assertEqual(set(parsed), {"sentinel", "cpp-clangd", "game-dev-memory"})
        self.assertEqual(parsed["game-dev-memory"]["transport"]["env"]["ECC_MEMORY_HARNESS"], "codex")


if __name__ == "__main__":
    unittest.main()
