# Sanitizer Flags, CMake Presets, and Triage Commands

## CMake Sanitizer Configuration

### ASan + UBSan (Clang or GCC)
```bash
cmake -B build-asan -G Ninja \
  -DCMAKE_BUILD_TYPE=RelWithDebInfo \
  -DCMAKE_C_FLAGS="-fsanitize=address,undefined -fno-omit-frame-pointer -fno-optimize-sibling-calls -g" \
  -DCMAKE_CXX_FLAGS="-fsanitize=address,undefined -fno-omit-frame-pointer -fno-optimize-sibling-calls -g" \
  -DCMAKE_EXE_LINKER_FLAGS="-fsanitize=address,undefined" \
  -DCMAKE_SHARED_LINKER_FLAGS="-fsanitize=address,undefined"
```

### TSan (separate build — incompatible with ASan)
```bash
cmake -B build-tsan -G Ninja \
  -DCMAKE_BUILD_TYPE=RelWithDebInfo \
  -DCMAKE_C_FLAGS="-fsanitize=thread -fno-omit-frame-pointer -g" \
  -DCMAKE_CXX_FLAGS="-fsanitize=thread -fno-omit-frame-pointer -g" \
  -DCMAKE_EXE_LINKER_FLAGS="-fsanitize=thread"
```

### libFuzzer + ASan + UBSan (Clang)
```bash
clang++ -std=c++20 -O1 -g -fno-omit-frame-pointer \
  -fsanitize=fuzzer,address,undefined \
  fuzz_target.cpp target_codec.cpp -o fuzz_target
```

## Runtime Environment Variables

```bash
export ASAN_OPTIONS="halt_on_error=1:abort_on_error=1:strict_string_checks=1:detect_stack_use_after_return=1:check_initialization_order=1:detect_leaks=1"
export UBSAN_OPTIONS="print_stacktrace=1:halt_on_error=1:report_error_type=1"
export TSAN_OPTIONS="halt_on_error=1:second_deadlock_stack=1"
```

If an external graphics/audio driver causes unrelated leak reports during full-binary tests, scope a suppression file instead of disabling leak checks globally:
```bash
export LSAN_OPTIONS="suppressions=/path/to/lsan.supp:print_suppressions=0"
```

## libFuzzer Campaign & Triage Commands

```bash
# Run bounded campaign with dictionary, memory/time limits, and disk artifact dir
./fuzz_target corpus/ \
  -dict=protocol.dict \
  -max_len=65536 \
  -max_total_time=120 \
  -rss_limit_mb=2048 \
  -timeout=10 \
  -artifact_prefix=./artifacts/

# Merge & minimize corpus
mkdir -p corpus_min
./fuzz_target -merge=1 corpus_min corpus/

# Reproduce and minimize a single crasher
./fuzz_target ./artifacts/crash-<hash>
./fuzz_target -minimize_crash=1 -max_total_time=30 ./artifacts/crash-<hash>

# Non-interactive GDB backtrace on a crashing input
gdb --batch -ex "run ./artifacts/crash-<hash>" -ex "bt full" --args ./fuzz_target
```
