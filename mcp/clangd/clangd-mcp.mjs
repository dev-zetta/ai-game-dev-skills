#!/usr/bin/env node
/**
 * Zero-dependency Node 18+ MCP server bridging Antigravity / MCP clients to clangd (LSP).
 * Spawns clangd lazily on first C++ query and auto-discovers compile_commands.json per repo.
 */

import { spawn, spawnSync } from 'node:child_process';
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath, pathToFileURL } from 'node:url';

const JSONRPC_VERSION = '2.0';
const LATEST_PROTOCOL_VERSION = '2025-11-25';
const SUPPORTED_PROTOCOL_VERSIONS = Object.freeze([
  LATEST_PROTOCOL_VERSION,
  '2025-06-18',
  '2025-03-26',
  '2024-11-05',
  '2024-10-07',
]);

const DEFAULT_TIMEOUT_MS = 15000;
const MAX_RESULTS = 100;

const COMMON_BUILD_DIRS = Object.freeze([
  '.',
  'build',
  'build-mwnet-release',
  'build-mwnet-validation',
  'build-release',
  'build-debug',
  'out/build',
  'cmake-build-debug',
  'cmake-build-release',
]);

const TOOL_DEFINITIONS = Object.freeze([
  {
    name: 'cpp_status',
    description: 'Check clangd availability, version, detected C++ project root, and compile_commands.json path.',
    inputSchema: {
      type: 'object',
      additionalProperties: false,
      properties: {
        projectRoot: { type: 'string', description: 'Optional C++ project root directory.' },
        compileCommandsDir: { type: 'string', description: 'Optional directory containing compile_commands.json.' },
      },
    },
  },
  {
    name: 'cpp_symbol_search',
    description: 'Search C++ symbols (classes, structs, functions, enums, methods) across the workspace via clangd.',
    inputSchema: {
      type: 'object',
      additionalProperties: false,
      required: ['query'],
      properties: {
        query: { type: 'string', minLength: 1, maxLength: 200 },
        projectRoot: { type: 'string', description: 'Optional C++ project root directory.' },
        compileCommandsDir: { type: 'string', description: 'Optional directory containing compile_commands.json.' },
        limit: { type: 'integer', minimum: 1, maximum: MAX_RESULTS, default: 30 },
      },
    },
  },
  {
    name: 'cpp_document_symbols',
    description: 'List semantic symbols (namespaces, classes, functions, fields) in a C/C++ file.',
    inputSchema: {
      type: 'object',
      additionalProperties: false,
      required: ['filePath'],
      properties: {
        filePath: { type: 'string', minLength: 1 },
        projectRoot: { type: 'string' },
        compileCommandsDir: { type: 'string' },
      },
    },
  },
  {
    name: 'cpp_definition',
    description: 'Go to the semantic definition of the C/C++ symbol at a 1-based line and column.',
    inputSchema: {
      type: 'object',
      additionalProperties: false,
      required: ['filePath', 'line', 'column'],
      properties: {
        filePath: { type: 'string', minLength: 1 },
        line: { type: 'integer', minimum: 1 },
        column: { type: 'integer', minimum: 1 },
        projectRoot: { type: 'string' },
        compileCommandsDir: { type: 'string' },
      },
    },
  },
  {
    name: 'cpp_references',
    description: 'Find semantic references to the C/C++ symbol at a 1-based line and column.',
    inputSchema: {
      type: 'object',
      additionalProperties: false,
      required: ['filePath', 'line', 'column'],
      properties: {
        filePath: { type: 'string', minLength: 1 },
        line: { type: 'integer', minimum: 1 },
        column: { type: 'integer', minimum: 1 },
        includeDeclaration: { type: 'boolean', default: true },
        limit: { type: 'integer', minimum: 1, maximum: MAX_RESULTS, default: 50 },
        projectRoot: { type: 'string' },
        compileCommandsDir: { type: 'string' },
      },
    },
  },
  {
    name: 'cpp_hover',
    description: 'Inspect the resolved C/C++ type, signature, and doc comment at a 1-based line and column.',
    inputSchema: {
      type: 'object',
      additionalProperties: false,
      required: ['filePath', 'line', 'column'],
      properties: {
        filePath: { type: 'string', minLength: 1 },
        line: { type: 'integer', minimum: 1 },
        column: { type: 'integer', minimum: 1 },
        projectRoot: { type: 'string' },
        compileCommandsDir: { type: 'string' },
      },
    },
  },
  {
    name: 'cpp_diagnostics',
    description: 'Get clangd compiler diagnostics (errors and warnings) for a C/C++ source or header file.',
    inputSchema: {
      type: 'object',
      additionalProperties: false,
      required: ['filePath'],
      properties: {
        filePath: { type: 'string', minLength: 1 },
        waitMs: { type: 'integer', minimum: 100, maximum: 10000, default: 1500 },
        projectRoot: { type: 'string' },
        compileCommandsDir: { type: 'string' },
      },
    },
  },
]);

function getClangdBinary() {
  return process.env.CLANGD_BIN || 'clangd';
}

function probeClangd() {
  const bin = getClangdBinary();
  const res = spawnSync(bin, ['--version'], { encoding: 'utf8', timeout: 5000 });
  if (res.error || res.status !== 0) {
    return {
      found: false,
      binary: bin,
      version: null,
      installHint:
        'Install clangd (Ubuntu/Debian: sudo apt install clangd | macOS: brew install llvm | Windows: winget install LLVM.LLVM) and generate compile_commands.json via cmake -DCMAKE_EXPORT_COMPILE_COMMANDS=ON.',
    };
  }
  const firstLine = String(res.stdout || res.stderr || '').split(/\r?\n/)[0]?.trim() || 'unknown';
  return { found: true, binary: bin, version: firstLine };
}

function detectProjectRoot(filePath, explicitRoot) {
  if (explicitRoot) return path.resolve(explicitRoot);
  if (process.env.CLANGD_PROJECT_ROOT) return path.resolve(process.env.CLANGD_PROJECT_ROOT);
  let cur = filePath ? path.dirname(path.resolve(filePath)) : process.cwd();
  let cmakeRoot = null;
  while (true) {
    if (fs.existsSync(path.join(cur, '.git'))) return cur;
    if (fs.existsSync(path.join(cur, 'CMakeLists.txt'))) cmakeRoot = cur;
    const parent = path.dirname(cur);
    if (parent === cur) break;
    cur = parent;
  }
  return cmakeRoot || process.cwd();
}

function detectCompileCommandsDir(projectRoot, explicitDir) {
  const candidates = [];
  if (explicitDir) candidates.push(path.resolve(explicitDir));
  if (process.env.CLANGD_COMPILE_COMMANDS_DIR) {
    candidates.push(path.resolve(process.env.CLANGD_COMPILE_COMMANDS_DIR));
  }
  for (const rel of COMMON_BUILD_DIRS) {
    candidates.push(path.resolve(projectRoot, rel));
  }
  for (const dir of candidates) {
    if (fs.existsSync(path.join(dir, 'compile_commands.json'))) {
      return dir;
    }
  }
  return null;
}

function guessLanguageId(filePath) {
  const ext = path.extname(filePath).toLowerCase();
  if (ext === '.c') return 'c';
  if (ext === '.m') return 'objective-c';
  if (ext === '.mm') return 'objective-cpp';
  return 'cpp';
}

function formatLocation(loc) {
  if (!loc) return null;
  const uri = loc.uri || loc.targetUri;
  const range = loc.range || loc.targetSelectionRange || loc.targetRange;
  if (!uri || !range) return null;
  let fsPath = uri;
  try {
    if (uri.startsWith('file://')) fsPath = fileURLToPath(uri);
  } catch {
    // Keep raw URI on conversion failure
  }
  return {
    file: fsPath,
    line: (range.start?.line ?? 0) + 1,
    column: (range.start?.character ?? 0) + 1,
    endLine: (range.end?.line ?? 0) + 1,
    endColumn: (range.end?.character ?? 0) + 1,
  };
}

const SYMBOL_KIND_NAMES = Object.freeze({
  1: 'File', 2: 'Module', 3: 'Namespace', 4: 'Package', 5: 'Class',
  6: 'Method', 7: 'Property', 8: 'Field', 9: 'Constructor', 10: 'Enum',
  11: 'Interface', 12: 'Function', 13: 'Variable', 14: 'Constant',
  15: 'String', 16: 'Number', 17: 'Boolean', 18: 'Array', 19: 'Object',
  20: 'Key', 21: 'Null', 22: 'EnumMember', 23: 'Struct', 24: 'Event',
  25: 'Operator', 26: 'TypeParameter',
});

const SEVERITY_NAMES = Object.freeze({
  1: 'error',
  2: 'warning',
  3: 'info',
  4: 'hint',
});

class ClangdSession {
  constructor(projectRoot, compileCommandsDir) {
    this.projectRoot = projectRoot;
    this.compileCommandsDir = compileCommandsDir;
    this.proc = null;
    this.nextId = 1;
    this.pending = new Map();
    this.buffer = Buffer.alloc(0);
    this.openDocs = new Map(); // uri -> { version, mtimeMs }
    this.diagnostics = new Map(); // uri -> Diagnostic[]
    this.diagWaiters = new Map(); // uri -> Array<() => void>
    this.initialized = false;
  }

  async start() {
    if (this.initialized && this.proc && !this.proc.killed) return;
    const probe = probeClangd();
    if (!probe.found) {
      throw new Error(`clangd binary not found (${probe.binary}). ${probe.installHint}`);
    }

    const args = ['--background-index', '--header-insertion=never', '--pch-storage=memory'];
    if (this.compileCommandsDir) {
      args.push(`--compile-commands-dir=${this.compileCommandsDir}`);
    }

    this.proc = spawn(probe.binary, args, {
      cwd: this.projectRoot,
      stdio: ['pipe', 'pipe', 'pipe'],
    });

    this.proc.stdout.on('data', (chunk) => this._onStdout(chunk));
    this.proc.stderr.on('data', () => {
      // Drain stderr to prevent pipe backpressure
    });
    this.proc.on('exit', () => {
      for (const [, entry] of this.pending) {
        clearTimeout(entry.timer);
        entry.reject(new Error('clangd process exited unexpectedly'));
      }
      this.pending.clear();
      this.initialized = false;
      this.proc = null;
    });

    const rootUri = pathToFileURL(this.projectRoot).href;
    await this.request('initialize', {
      processId: process.pid,
      rootUri,
      capabilities: {
        textDocument: {
          hover: { contentFormat: ['markdown', 'plaintext'] },
          documentSymbol: { hierarchicalDocumentSymbolSupport: true },
          definition: { linkSupport: true },
          references: {},
          publishDiagnostics: {},
        },
        workspace: {
          symbol: {},
        },
      },
      workspaceFolders: [{ uri: rootUri, name: path.basename(this.projectRoot) }],
    });
    this.notify('initialized', {});
    this.initialized = true;
  }

  _send(msg) {
    if (!this.proc || this.proc.killed) throw new Error('clangd is not running');
    const body = Buffer.from(JSON.stringify(msg), 'utf8');
    const header = Buffer.from(`Content-Length: ${body.length}\r\n\r\n`, 'utf8');
    this.proc.stdin.write(Buffer.concat([header, body]));
  }

  notify(method, params) {
    this._send({ jsonrpc: JSONRPC_VERSION, method, params });
  }

  request(method, params, timeoutMs = DEFAULT_TIMEOUT_MS) {
    const id = this.nextId++;
    return new Promise((resolve, reject) => {
      const timer = setTimeout(() => {
        this.pending.delete(id);
        reject(new Error(`clangd request timed out after ${timeoutMs}ms: ${method}`));
      }, timeoutMs);
      this.pending.set(id, { resolve, reject, timer });
      try {
        this._send({ jsonrpc: JSONRPC_VERSION, id, method, params });
      } catch (err) {
        clearTimeout(timer);
        this.pending.delete(id);
        reject(err);
      }
    });
  }

  _onStdout(chunk) {
    this.buffer = Buffer.concat([this.buffer, chunk]);
    while (true) {
      const headerEnd = this.buffer.indexOf('\r\n\r\n');
      if (headerEnd === -1) break;
      const headerText = this.buffer.subarray(0, headerEnd).toString('utf8');
      const match = /Content-Length:\s*(\d+)/i.exec(headerText);
      if (!match) {
        this.buffer = this.buffer.subarray(headerEnd + 4);
        continue;
      }
      const len = Number(match[1]);
      const bodyStart = headerEnd + 4;
      if (this.buffer.length < bodyStart + len) break;
      const bodyText = this.buffer.subarray(bodyStart, bodyStart + len).toString('utf8');
      this.buffer = this.buffer.subarray(bodyStart + len);
      try {
        this._handleMessage(JSON.parse(bodyText));
      } catch {
        // Ignore malformed LSP frame
      }
    }
  }

  _handleMessage(msg) {
    if (msg.id !== undefined && this.pending.has(msg.id)) {
      const entry = this.pending.get(msg.id);
      this.pending.delete(msg.id);
      clearTimeout(entry.timer);
      if (msg.error) {
        entry.reject(new Error(msg.error.message || 'clangd LSP error'));
      } else {
        entry.resolve(msg.result);
      }
      return;
    }
    if (msg.method === 'textDocument/publishDiagnostics' && msg.params?.uri) {
      const uri = msg.params.uri;
      this.diagnostics.set(uri, Array.isArray(msg.params.diagnostics) ? msg.params.diagnostics : []);
      const waiters = this.diagWaiters.get(uri);
      if (waiters) {
        this.diagWaiters.delete(uri);
        for (const fn of waiters) fn();
      }
    }
  }

  ensureDocumentOpen(filePath) {
    const absPath = path.resolve(filePath);
    if (!fs.existsSync(absPath)) {
      throw new Error(`File not found: ${absPath}`);
    }
    const stat = fs.statSync(absPath);
    const uri = pathToFileURL(absPath).href;
    const prev = this.openDocs.get(uri);
    if (prev && prev.mtimeMs === stat.mtimeMs) {
      return uri;
    }
    const text = fs.readFileSync(absPath, 'utf8');
    if (!prev) {
      this.openDocs.set(uri, { version: 1, mtimeMs: stat.mtimeMs });
      this.notify('textDocument/didOpen', {
        textDocument: {
          uri,
          languageId: guessLanguageId(absPath),
          version: 1,
          text,
        },
      });
    } else {
      const nextVersion = prev.version + 1;
      this.openDocs.set(uri, { version: nextVersion, mtimeMs: stat.mtimeMs });
      this.notify('textDocument/didChange', {
        textDocument: { uri, version: nextVersion },
        contentChanges: [{ text }],
      });
    }
    return uri;
  }

  waitForDiagnostics(uri, waitMs) {
    return new Promise((resolve) => {
      const timer = setTimeout(() => {
        const list = this.diagWaiters.get(uri);
        if (list) {
          const idx = list.indexOf(onDiag);
          if (idx !== -1) list.splice(idx, 1);
        }
        resolve(this.diagnostics.get(uri) || []);
      }, waitMs);
      const onDiag = () => {
        clearTimeout(timer);
        resolve(this.diagnostics.get(uri) || []);
      };
      const list = this.diagWaiters.get(uri) || [];
      list.push(onDiag);
      this.diagWaiters.set(uri, list);
    });
  }

  stop() {
    if (this.proc && !this.proc.killed) {
      try {
        this.proc.kill('SIGTERM');
      } catch {
        // Ignore shutdown errors
      }
    }
    this.proc = null;
    this.initialized = false;
    this.openDocs.clear();
    this.diagnostics.clear();
  }
}

let activeSession = null;

async function getSession(filePath, explicitRoot, explicitCompileDir) {
  const projectRoot = detectProjectRoot(filePath, explicitRoot);
  const compileCommandsDir = detectCompileCommandsDir(projectRoot, explicitCompileDir);
  if (
    activeSession &&
    activeSession.projectRoot === projectRoot &&
    activeSession.compileCommandsDir === compileCommandsDir &&
    activeSession.initialized
  ) {
    return activeSession;
  }
  if (activeSession) {
    activeSession.stop();
  }
  activeSession = new ClangdSession(projectRoot, compileCommandsDir);
  await activeSession.start();
  return activeSession;
}

function flattenDocSymbols(symbols, out = [], prefix = '') {
  if (!Array.isArray(symbols)) return out;
  for (const sym of symbols) {
    const name = prefix ? `${prefix}::${sym.name}` : sym.name;
    const range = sym.selectionRange || sym.range || sym.location?.range;
    out.push({
      name,
      kind: SYMBOL_KIND_NAMES[sym.kind] || String(sym.kind),
      line: range ? (range.start?.line ?? 0) + 1 : null,
      endLine: range ? (range.end?.line ?? 0) + 1 : null,
    });
    if (Array.isArray(sym.children) && sym.children.length > 0) {
      flattenDocSymbols(sym.children, out, name);
    }
  }
  return out;
}

async function callTool(name, args = {}) {
  if (name === 'cpp_status') {
    const probe = probeClangd();
    const projectRoot = detectProjectRoot(null, args.projectRoot);
    const compileCommandsDir = detectCompileCommandsDir(projectRoot, args.compileCommandsDir);
    return {
      clangdFound: probe.found,
      clangdBinary: probe.binary,
      clangdVersion: probe.version,
      installHint: probe.installHint || null,
      projectRoot,
      compileCommandsPath: compileCommandsDir
        ? path.join(compileCommandsDir, 'compile_commands.json')
        : null,
      sessionRunning: Boolean(activeSession && activeSession.initialized),
    };
  }

  if (name === 'cpp_symbol_search') {
    const session = await getSession(null, args.projectRoot, args.compileCommandsDir);
    const raw = await session.request('workspace/symbol', { query: args.query });
    const limit = Math.min(Math.max(Number(args.limit) || 30, 1), MAX_RESULTS);
    const items = (Array.isArray(raw) ? raw : []).slice(0, limit).map((s) => ({
      name: s.name,
      container: s.containerName || null,
      kind: SYMBOL_KIND_NAMES[s.kind] || String(s.kind),
      location: formatLocation(s.location),
    }));
    return {
      projectRoot: session.projectRoot,
      compileCommandsDir: session.compileCommandsDir,
      count: items.length,
      symbols: items,
    };
  }

  if (name === 'cpp_document_symbols') {
    const session = await getSession(args.filePath, args.projectRoot, args.compileCommandsDir);
    const uri = session.ensureDocumentOpen(args.filePath);
    const raw = await session.request('textDocument/documentSymbol', { textDocument: { uri } });
    const symbols = flattenDocSymbols(raw);
    return { file: path.resolve(args.filePath), count: symbols.length, symbols };
  }

  if (name === 'cpp_definition') {
    const session = await getSession(args.filePath, args.projectRoot, args.compileCommandsDir);
    const uri = session.ensureDocumentOpen(args.filePath);
    const raw = await session.request('textDocument/definition', {
      textDocument: { uri },
      position: { line: args.line - 1, character: args.column - 1 },
    });
    const list = Array.isArray(raw) ? raw : raw ? [raw] : [];
    return { definitions: list.map(formatLocation).filter(Boolean) };
  }

  if (name === 'cpp_references') {
    const session = await getSession(args.filePath, args.projectRoot, args.compileCommandsDir);
    const uri = session.ensureDocumentOpen(args.filePath);
    const raw = await session.request('textDocument/references', {
      textDocument: { uri },
      position: { line: args.line - 1, character: args.column - 1 },
      context: { includeDeclaration: args.includeDeclaration !== false },
    });
    const limit = Math.min(Math.max(Number(args.limit) || 50, 1), MAX_RESULTS);
    const refs = (Array.isArray(raw) ? raw : []).slice(0, limit).map(formatLocation).filter(Boolean);
    return { count: refs.length, references: refs };
  }

  if (name === 'cpp_hover') {
    const session = await getSession(args.filePath, args.projectRoot, args.compileCommandsDir);
    const uri = session.ensureDocumentOpen(args.filePath);
    const raw = await session.request('textDocument/hover', {
      textDocument: { uri },
      position: { line: args.line - 1, character: args.column - 1 },
    });
    if (!raw || !raw.contents) return { hover: null };
    const contents =
      typeof raw.contents === 'string'
        ? raw.contents
        : Array.isArray(raw.contents)
          ? raw.contents.map((c) => (typeof c === 'string' ? c : c.value)).join('\n')
          : raw.contents.value || '';
    return { hover: contents };
  }

  if (name === 'cpp_diagnostics') {
    const session = await getSession(args.filePath, args.projectRoot, args.compileCommandsDir);
    const uri = session.ensureDocumentOpen(args.filePath);
    const waitMs = Math.min(Math.max(Number(args.waitMs) || 1500, 100), 10000);
    const raw = await session.waitForDiagnostics(uri, waitMs);
    const diagnostics = raw.slice(0, MAX_RESULTS).map((d) => ({
      severity: SEVERITY_NAMES[d.severity] || 'unknown',
      line: (d.range?.start?.line ?? 0) + 1,
      column: (d.range?.start?.character ?? 0) + 1,
      code: d.code ?? null,
      message: d.message,
    }));
    return { file: path.resolve(args.filePath), count: diagnostics.length, diagnostics };
  }

  throw new Error(`Unknown tool: ${name}`);
}

// --- MCP JSON-RPC stdio transport (supports newline-delimited JSON and Content-Length framing) ---
let useContentLength = false;
let stdinBuffer = Buffer.alloc(0);

function writeMessage(payload) {
  const json = JSON.stringify(payload);
  if (useContentLength) {
    const body = Buffer.from(json, 'utf8');
    process.stdout.write(`Content-Length: ${body.length}\r\n\r\n`);
    process.stdout.write(body);
  } else {
    process.stdout.write(`${json}\n`);
  }
}

async function handleRpc(msg) {
  if (!msg || typeof msg !== 'object') return;
  const { id, method, params } = msg;

  if (method === 'notifications/initialized' || method === 'initialized') return;

  if (method === 'initialize') {
    const clientVersion = params?.protocolVersion;
    const protocolVersion = SUPPORTED_PROTOCOL_VERSIONS.includes(clientVersion)
      ? clientVersion
      : LATEST_PROTOCOL_VERSION;
    writeMessage({
      jsonrpc: JSONRPC_VERSION,
      id,
      result: {
        protocolVersion,
        capabilities: { tools: {} },
        serverInfo: { name: 'cpp-clangd', version: '1.0.0' },
      },
    });
    return;
  }

  if (method === 'ping') {
    writeMessage({ jsonrpc: JSONRPC_VERSION, id, result: {} });
    return;
  }

  if (method === 'tools/list') {
    writeMessage({
      jsonrpc: JSONRPC_VERSION,
      id,
      result: { tools: TOOL_DEFINITIONS },
    });
    return;
  }

  if (method === 'tools/call') {
    try {
      const result = await callTool(params?.name, params?.arguments || {});
      writeMessage({
        jsonrpc: JSONRPC_VERSION,
        id,
        result: {
          content: [{ type: 'text', text: JSON.stringify(result, null, 2) }],
        },
      });
    } catch (err) {
      writeMessage({
        jsonrpc: JSONRPC_VERSION,
        id,
        result: {
          isError: true,
          content: [{ type: 'text', text: String(err?.message || err) }],
        },
      });
    }
    return;
  }

  if (id !== undefined) {
    writeMessage({
      jsonrpc: JSONRPC_VERSION,
      id,
      error: { code: -32601, message: `Method not found: ${method}` },
    });
  }
}

function drainStdin() {
  while (stdinBuffer.length > 0) {
    const head = stdinBuffer.subarray(0, 32).toString('utf8');
    if (/^Content-Length:/i.test(head)) {
      useContentLength = true;
      const headerEnd = stdinBuffer.indexOf('\r\n\r\n');
      if (headerEnd === -1) return;
      const headerText = stdinBuffer.subarray(0, headerEnd).toString('utf8');
      const match = /Content-Length:\s*(\d+)/i.exec(headerText);
      if (!match) {
        stdinBuffer = stdinBuffer.subarray(headerEnd + 4);
        continue;
      }
      const len = Number(match[1]);
      const bodyStart = headerEnd + 4;
      if (stdinBuffer.length < bodyStart + len) return;
      const raw = stdinBuffer.subarray(bodyStart, bodyStart + len).toString('utf8');
      stdinBuffer = stdinBuffer.subarray(bodyStart + len);
      try {
        void handleRpc(JSON.parse(raw));
      } catch {
        // Ignore malformed JSON
      }
    } else {
      const nl = stdinBuffer.indexOf('\n');
      if (nl === -1) return;
      const line = stdinBuffer.subarray(0, nl).toString('utf8').trim();
      stdinBuffer = stdinBuffer.subarray(nl + 1);
      if (!line) continue;
      try {
        void handleRpc(JSON.parse(line));
      } catch {
        // Ignore malformed JSON
      }
    }
  }
}

process.stdin.on('data', (chunk) => {
  stdinBuffer = Buffer.concat([stdinBuffer, chunk]);
  drainStdin();
});

process.stdin.on('end', () => {
  if (activeSession) activeSession.stop();
  process.exit(0);
});

process.on('SIGINT', () => {
  if (activeSession) activeSession.stop();
  process.exit(0);
});

process.on('SIGTERM', () => {
  if (activeSession) activeSession.stop();
  process.exit(0);
});
