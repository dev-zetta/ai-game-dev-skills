---
name: openarcanum-smoke-verify
description: >-
  Run OpenArcanum builds, memory-capped single-case unit/authority regressions,
  3-lane MicroProfiler captures, and clean-profile Linux AppImage desktop route
  and checkpoint-reload verifications using disk-backed local-tmp scratch. Use
  whenever testing, profiling, or qualifying OpenArcanum authority, client,
  script, or packaging changes.
license: MIT
---

# OpenArcanum Isolated Verification, Memory Caps & MicroProfiler

Run from the `OpenArcanum` checkout root containing `scripts/with-local-tmp.mts`.
`/tmp` is often RAM-backed `tmpfs` — never place test worlds, `esbuild` bundles,
extraction trees, or logs there. Always preserve required OS IPC paths such as
`/tmp/.X11-unix`.

## Core Verification Rules

1. **Wrap Every Command in `with-local-tmp.mts`**
   - Use `node scripts/with-local-tmp.mts <command> ...` or `npm run local -- <command> ...` so `TMPDIR`, `TMP`, `TEMP`, and `java.io.tmpdir` point to `local-tmp/` and `prlimit` / V8 caps (`2 GiB` heap, `8 GiB` writable `VmData`, core dumps disabled) apply to all child processes.
   - Store transient logs in `local-tmp/logs/` and durable verification receipts under ignored `local-data/test-results/`.
   - Run heavy builds, full test suites, Electron sessions, and Oracle jobs **sequentially** (never overlap two heavy jobs).

2. **Isolate Multi-Fixture & ClientEngine Tests Under Focused Caps**
   - Diagnose focused failures one file or one `--test-name-pattern` case per fresh Node process under `512 MiB` heap, `--max-semi-space-size=8`, and `1 GiB` data ceiling. Never raise memory caps or combine `ClientEngine`-bundling suites with `--test-isolation=none` to mask retention.
   - Long original-data clock loops must yield an event-loop turn between frames (`setImmediate` or `advanceSimulationAsync` at committed animation boundaries — never inside an open transaction).
   - Never pass pooled entities, components, managers, sectors, or maps directly to deep equality assertions; compare boolean identity or bounded scalar projections.

3. **Profile Authority Ticks & PixiJS Frames with the 3-Lane MicroProfiler**
   - Distinguish **Tick wall time**, synchronous **Tick step work**, **Between-step wait**, and renderer **Scene update / Pixi draw submission** (`docs/MICROPROFILER.md`). Renderer and authority lanes execute in separate processes — do not sum their spans to infer tick duration.
   - Run MicroProfiler (`--microprofiler` / `--profile-output`) and V8 CPU sampling (`--profile`) in **separate** invocations on matched data and caps, and report Walk / active tick `p95` honestly against the `50 ms` target.

4. **Qualify Packaged Linux AppImages in Clean XDG Profiles**
   - Verify packaged offline import, renderer sandbox isolation (`nodeIntegration: false`, `contextIsolation: true`, `sandbox: true`), two-session campaign play, and fresh-process checkpoint reload via `scripts/verify-alpha-package-desktop.mts --profile-root ... --xvfb`.

5. **Pair Headless Verification with Live Visual WebGPU Playtesting**
   - Never rely on headless unit or smoke tests alone for gameplay, UI/HUD, dialogue, inventory, or renderer changes. Visually inspect live WebGPU screenshots (`--game-screenshot=local-data/research/<date>-<topic>` or interactive `openarcanum-playtest-perfetto`) and cross-check original-game parity with `arcanum-oracle-audit`.

Read [local-tmp, test isolation, and profiling](references/local-tmp-and-profiling.md)
for exact CLI invocations, single-case suite lists, standalone authority profiling,
and clean-profile AppImage verification commands.
