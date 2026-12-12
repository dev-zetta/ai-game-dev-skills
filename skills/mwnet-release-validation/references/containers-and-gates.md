# Containers and gates

Run from the TES3MP / MWNet checkout root. Ensure all output and scratch paths reside on persistent disk (tmpfs/ramfs paths are rejected by `CI/mwnet_temp.py` and the container wrappers).

## 1. Disk-backed local builds and Python/native control suites

Always execute compilers, CMake/CTest, packaging scripts, and Python `unittest`/`pytest` checks through `CI/with_disk_tmp.sh`:

```sh
# Confirm validated persistent-disk scratch root (defaults to ./tmp)
python3 CI/mwnet_temp.py --print-root

# Run fast host Python control, notice, recovery-snapshot, and container-tmp regressions
bash CI/with_disk_tmp.sh python3 -m unittest discover -s CI -p 'test_*.py'
bash CI/with_disk_tmp.sh python3 -m unittest discover -s CI/tests -p 'test_*.py'

# Lua API compatibility and Linux candidate build/smoke helpers
bash CI/with_disk_tmp.sh bash CI/check_mwnet_lua_api.sh
bash CI/with_disk_tmp.sh bash CI/run_integration_tests.sh
```

## 2. Unattended rendered gameplay gate (`docs/AUTOMATED_GAMEPLAY.md`)

Drives real rendered MWNet client instances (under container `Xvfb` + `FFmpeg`) against an encrypted loopback server with a read-only mount of legally installed Morrowind `Data Files`. Pass a fresh, non-existent persistent-disk output directory and pin `--expected-commit`:

```sh
docker --context default build -f Dockerfile.mwnet -t mwnet-gameplay-builder:automated .

MWNET_DOCKER_CONTEXT=default bash CI/run_mwnet_gameplay_container.sh \
  /absolute/path/to/build \
  "/absolute/path/to/Morrowind/Data Files" \
  /persistent-disk/new-gameplay-run \
  --record-video \
  --expected-commit "$(git rev-parse HEAD)"
```

- For extracted release archives, also export `MWNET_GAMEPLAY_PACKAGE_ROOT=/absolute/path/to/extracted-package` and `--expected-procedure-revision` when QA tooling advances separately from the runtime tag.
- A zero process exit never overrides a failed or incomplete `gameplay-receipt.json`. Every planned assertion must appear in order with one terminal `PASS`.

## 3. Quiescent backup, WAL directory backup, and upgrade/rollback gate (`docs/AUTOMATED_RECOVERY.md`)

Consumes an accepted gameplay run's `server` directory (with matching `gameplay-receipt.json`) and a source-qualified `native-build-receipt.json`:

```sh
MWNET_DOCKER_CONTEXT=default bash CI/run_mwnet_recovery_container.sh \
  /absolute/path/to/extracted-package \
  /absolute/path/to/exact-candidate-native-build \
  /absolute/path/to/native-build-receipt.json \
  /absolute/path/to/completed-gameplay-run/server \
  /persistent-disk/new-recovery-run \
  --expected-commit FULL_RUNTIME_COMMIT
```

Optionally export `MWNET_RECOVERY_OLD_ARCHIVE` and `MWNET_RECOVERY_OLD_SHA256` to verify cross-version persistence upgrade and pre-upgrade snapshot rollback.

## 4. Sixteen-peer & directory-outage preflight and overnight gate (`docs/OVERNIGHT_VALIDATION.md`)

Run a short 30–60s preflight first (`overnightAccepted: false`), then launch the detached 28,800s (8-hour) workload when sustained-operation qualification is required (`restart=no`):

```sh
# 16-peer + directory-outage Docker preflight
MWNET_DOCKER_CONTEXT=default bash CI/run_mwnet_overnight_container.sh \
  /absolute/path/to/overnight-validation-tools \
  /persistent-disk/new-preflight \
  --runtime-commit FULL_RUNTIME_COMMIT \
  --preflight --seconds 30 --clients 16 --latency-ms 75

# Full 8-hour detached sustained run
MWNET_DOCKER_CONTEXT=default \
MWNET_OVERNIGHT_DETACH=1 \
MWNET_OVERNIGHT_CONTAINER_NAME=mwnet-overnight-candidate \
bash CI/run_mwnet_overnight_container.sh \
  /absolute/path/to/overnight-validation-tools \
  /persistent-disk/new-overnight \
  --runtime-commit FULL_RUNTIME_COMMIT \
  --procedure-revision "$(git rev-parse HEAD)" \
  --seconds 28800 --clients 16 --latency-ms 75 --packet-loss-percent 2
```

## 5. Scratch lifecycle, redaction, and immutable verdicts

- Each container wrapper creates a private `0700` `.mwnet-tmp.<output-name>.XXXXXX` sibling on persistent disk and bind-mounts it at container `/tmp`. Never delete that directory while a container (especially a detached overnight run) is still running; remove only that specific scratch folder after confirming container exit and preserving receipts.
- Never publish credentials, private server/TLS keys, Xauthority cookies, raw fixture saves, or copyrighted Morrowind ESM/BSA content. Only reviewed structured receipts (`gameplay-receipt.json`, `recovery-receipt.json`, sanitized status exports), credential-free logs, and gameplay-only MP4 captures may be cited in `docs/release-evidence/`.
- Never alter `Audit verdict.md`, frozen input hashes, or failed/interrupted run records. Metadata-only or docs-only transitions may reuse applicable runtime evidence only when compiler inputs/hashes are verified and recorded per `RELEASE_GATES.md`.
