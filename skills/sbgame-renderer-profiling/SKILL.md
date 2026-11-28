---
name: sbgame-renderer-profiling
description: Diagnose and verify SBGame Electron renderer performance on Babylon.js WebGPU and WebGL2. Use for slow or stuttering races, native sustained benchmark and CPU profile review, or before-and-after checks of renderer optimizations.
license: MIT
---

# SBGame renderer profiling

Locate the SBGame checkout with `tools/performance/measure-race.mjs` and `docs/SUSTAINED_PERFORMANCE.md`. Read both in the current checkout before running a cell. The checked-out runner defines supported arguments, hardware, asset identities, evidence fields, and acceptance gates. Use the app’s pinned Babylon.js version when mapping sampled SDK calls to source.

- **Review evidence** when the user provides reports or asks why a run failed. Inspect `measurement.json` and the native log first. Check build, runner, workload, assets, observed backend, host, and window completeness before comparing runs. A complete timing window can fail startup or moving-pose gates.
- **Measure a change** with the native sustained runner on a compatible host. Hold scene, backend, quality, assets, GPU and display settings constant within a comparison. Keep captures, profiles, developer panels and competing GPU work outside the quiet timing window. Record the baseline before changing code and repeat a promising result against the preserved baseline.
- **Attribute a slowdown** with a post-window V8 profile for renderer JavaScript or separate GPU evidence for GPU costs. Trace the sampled functions to current source and distinguish CPU submission, simulation and presentation health, and GPU passes. Use a targeted benchmark for a suspected hot operation if the project has one.
- **Check correctness** with the relevant renderer, replay and visual checks from the project. Compare actual render output on both backends when the change affects shared code. Preserve the required quality preset and gameplay workload during qualification.

Read [benchmark and evidence](references/benchmark-and-evidence.md) for commands, the host fit check, and how to interpret native or diagnostic results. Report the run status, mean FPS, p95 and p99 frame intervals, startup and response gates, plus the local evidence location. Label a finding that only held in a microbenchmark or a CPU profile at that scope.
