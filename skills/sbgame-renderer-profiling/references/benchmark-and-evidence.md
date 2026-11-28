# Benchmark and evidence

## Native cell

Run from the SBGame root. Confirm the checkout’s documented build and asset prerequisites and let the runner validate the actual browser GPU adapter. The existing qualification path was designed for the Radeon AI PRO R9700 and checks PCI `1002:7551`, the renderer identity, and the requested backend. It expects an attached, visible, focused display and real Electron. The WebGPU cell uses the repo’s explicit research-only adapter flag. If a different PC fails the hardware or build preflight, record the unsupported condition and use the checkout’s documented diagnostics as appropriate for that host.

Check the working tree before building. Use reproducibly identified builds for baseline and candidate. The runner fingerprints `apps/desktop/dist` and verifies those bytes again after closing Electron. It expects `assets/speedbusters-assets.zip` with its pinned digest. An enhanced cell also requires the normally installed approved enhancement catalog. Keep generated evidence in SBGame’s local ignored directory.

```sh
flock -n .tools/visual-pipeline/gpu-diagnostic.lock node --import tsx tools/performance/measure-race.mjs california-day webgl2 original
flock -n .tools/visual-pipeline/gpu-diagnostic.lock node --import tsx tools/performance/measure-race.mjs california-day webgpu original
```

These are two serial cells. The lock directory must exist. Supported scenes in the current runner are `california-day`, `california-dusk`, `california-rain`, `louisiana-rain`, and `nevada-hazards`. The final argument is `original` or `enhanced`. Select a cell that demonstrates the reported issue. Use the same cell for repeated baseline and candidate timings. For a noisy result, compare baseline, candidate and a repeat of the preserved baseline with the same runner and environment.

The current contract is a six-car Arcade race at 1920×1080 Medium, with a stock Bel Ray on automatic driving and five NPCs. It samples real render-start intervals after 30 seconds of warmup for 180 seconds of measurement. The frame gates are mean ≥59 FPS, p95 ≤18 ms and p99 ≤33.3 ms. The separate startup and response gates include readiness, sampling and moving-pose checks. Use the checked-out contract for the full set of limits.

The runner prints the evidence directory and completion status. Inspect `measurement.json`, `native.log`, and the capture files in that directory. Preserve the raw interval window and failure details. `measured-pass` is the combined pass, `measured-startup-unmet` means the timing window completed after a startup miss, and `measured-target-unmet` means the frame or response gate failed. For `failed`, use the recorded phase and error to distinguish an invalid measurement from a later failure. Keep an interruption, fallback, mismatched asset, or changed render size visible in the record.

## Attribution and comparison

For Chromium renderer main-thread attribution, use the opt-in capture. It starts after the completed quiet window, once the race measurement owner is idle.

```sh
SBGAME_SUSTAINED_CPU_PROFILE=1 flock -n .tools/visual-pipeline/gpu-diagnostic.lock node --import tsx tools/performance/measure-race.mjs louisiana-rain webgpu enhanced
node tools/performance/analyze-renderer-cpu.mjs PATH_TO_EVIDENCE/renderer-after-window.cpuprofile
```

Use the original asset mode if the enhanced assets are unavailable and the issue reproduces on originals. `measurement.json` can retain `measuredStatus` when later profile capture fails. Read self samples separately from inclusive samples, which overlap. Validate built stack locations against the corresponding renderer source and Babylon version. Use these samples to prioritize a hypothesis. For GPU attribution, use a separate supported backend-specific GPU capture or pass counters. Report which instrumentation ran and whether it measured GPU execution or only submission. Inspect presentation health and native logs when repeated poses or long startup account for the observed issue.

For local-light binding and shadow-caster range changes, check the existing `tools/performance/benchmark-local-light-submission.mjs` and `tools/performance/benchmark-shadow-range.mjs`. Their baseline arguments point at the actual archived baseline modules, including relative imports. Use their differential output checks and serial operation timings. Whole-frame improvement needs comparable native timings that exceed baseline variation. A relative improvement and a still-unmet qualification gate can coexist.
