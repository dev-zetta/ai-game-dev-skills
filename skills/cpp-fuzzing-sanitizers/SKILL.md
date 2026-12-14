---
name: cpp-fuzzing-sanitizers
description: Write and run C/C++ libFuzzer harnesses, ASan/UBSan/TSan/LSan sanitizer builds, corpus minimization, and memory-safety triage for parsers, codecs, and network boundaries. Use when fuzzing untrusted inputs, running sanitizer suites, or auditing C++ memory safety.
license: MIT
---

# C/C++ Fuzzing & Sanitizers

Use this workflow when hardening or auditing C/C++ code that handles untrusted inputs: packet decoders, file/asset parsers, auth/crypto boundaries, scripting bridges, or persistence loaders.

## 1. Pick the Right Sanitizer Pairing

Sanitizers catch different bug classes and cannot all be combined in one binary:

- **Memory + UB (`-fsanitize=address,undefined`):** Default for unit tests, integration suites, and fuzzing. Catches heap/stack/global OOB, use-after-free, double-free, signed overflow, null deref, misaligned access, and invalid enum/shift UB. Add `-fno-omit-frame-pointer -fno-optimize-sibling-calls -g` for clean stack traces.
- **Data races (`-fsanitize=thread`):** Separate build (incompatible with ASan/LSan). Use for network I/O threads, worker queues, and shared caches.
- **Leak detection (`-fsanitize=leak` or ASan + `detect_leaks=1`):** Enable on Linux CI; disable only when a known third-party driver/GPU loader leaks outside your control (use a targeted `LSAN_OPTIONS=suppressions=...` file, never blanket suppression of project code).
- **Fail fast in CI:** Always set `UBSAN_OPTIONS=print_stacktrace=1:halt_on_error=1` and `ASAN_OPTIONS=abort_on_error=1:halt_on_error=1:strict_string_checks=1:detect_stack_use_after_return=1`.

## 2. Writing Effective `libFuzzer` Harnesses

Compile with Clang (`-fsanitize=fuzzer,address,undefined -g -O1` or `-O2`) and link only the target subsystem (codec, parser, validator) without spinning up graphics/windowing:

```cpp
#include <cstddef>
#include <cstdint>
#include <fuzzer/FuzzedDataProvider.h>

extern "C" int LLVMFuzzerTestOneInput(const uint8_t* data, size_t size) {
    if (size == 0 || size > 65536) return 0; // Enforce protocol/format cap
    FuzzedDataProvider fdp(data, size);
    // Drive the real decoder/parser/validator; never mutate global state across runs
    return 0;
}
```

Harness hygiene rules:
- **Deterministic & stateless:** Reset per-iteration state cleanly; avoid random seeds, wall-clock dependence, or cross-input global caches that cause non-reproducible crashes.
- **Bounded memory & time:** Pass `-rss_limit_mb=2048 -timeout=10 -max_len=<protocol_max>` so OOM/hang bugs surface as explicit findings instead of killing the host.
- **Disk-backed scratch:** Keep corpora, crash artifacts (`-artifact_prefix=...`), and temporary build/test files on disk-backed `TMPDIR` (never RAM `/tmp`).
- **Dictionaries & seed corpora:** Seed with valid minimal inputs (valid packet headers, minimal records) plus a `.dict` file of magic bytes, opcodes, and delimiters so the fuzzer bypasses shallow header checks quickly.

## 3. Running, Minimizing, and Retaining Regressions

1. **Bounded campaign:** Run with explicit time/run caps (`-max_total_time=120` or `-runs=100000`) and record target, flags, duration, exec/s, and coverage.
2. **Minimize corpus before committing:**
   ```bash
   mkdir -p corpus_min
   ./fuzz_target -merge=1 corpus_min corpus_raw
   ```
3. **Triage every crasher:**
   - Reproduce directly: `./fuzz_target crash-<sha1>`
   - Minimize the crashing input: `./fuzz_target -minimize_crash=1 -max_total_time=30 crash-<sha1>`
   - Ensure `LLVM_SYMBOLIZER_PATH` points to `llvm-symbolizer` (or inspect with `gdb --batch -ex run -ex bt --args ./fuzz_target crash-<sha1>`).
4. **Convert crashes into permanent regression tests:** Keep the minimized input in the test fixture suite and run it under ASan/UBSan in normal CTest runs so the bug can never regress.

## 4. C/C++ Memory & Integer Safety Review Checklist

When auditing C/C++ trust boundaries (even before fuzzing):
- **Integer overflow before allocation/indexing:** Check `count * sizeof(T)` and `offset + length` using checked arithmetic or bounds before `resize()`/`reserve()`/`memcpy()`.
- **Sticky fail-closed decoders:** On truncated or malformed input, stop decoding immediately and never commit partially decoded fields to live state.
- **Signed/unsigned & narrowing conversions:** Reject negative lengths cast to `size_t`; use fixed-width types (`uint32_t`, `int64_t`) on wire formats.
- **Lifetime & iterator invalidation:** Check raw pointers/references into `std::vector`/`std::unordered_map` across mutations, and `std::string_view`/`std::span` lifetimes across async boundaries.
- **Format strings & untrusted strings:** Never pass network/player/file strings as format strings to `printf`/`snprintf`/loggers.

See [sanitizer flags and CMake recipes](references/sanitizer-flags.md) for copy-paste CMake presets, environment variables, and triage commands.
