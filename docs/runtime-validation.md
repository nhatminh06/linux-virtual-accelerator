# Reproducible runtime qualification

The current executable candidate, hosted run links, and complete gate statuses
are in [qualification](qualification.md). The M1–M3 and M4 records below retain
their historical scope.

The driver, ABI, command queue, and per-client ownership are unchanged. M1 fixes
host test failure reporting; M2 tests the evidence harness independently of any
local artifacts; M3 builds and boots a fresh guest with bounded execution.

## Commands and resources

`make host-test` is the portable host regression command. `make check` also runs
it before dependency checks. `make test` still requires `/dev/vaccel` and must be
used in a guest. `VACCEL_DEVICE` overrides only that precondition for host
Makefile regression tests; it does not change the C tests' device path.

On x86-64 Linux, with a configured build tree and its matching bootable image:

```sh
KDIR=/path/to/matching/kernel-build KERNEL_IMAGE=/path/to/matching/vmlinuz \
  GUEST_CC=gcc COMPAT_CC=gcc \
  python3 scripts/runtime-validation.py --profile ordinary --output build/runtime-local
```

The output directory must be new. On this project's x86-64-v4 host, use
`GUEST_CC="$PWD/build/musl/bin/musl-gcc"` and
`COMPAT_CC="$PWD/build/musl-i386/bin/musl-gcc"` after the documented musl builds.
Run from a clean committed worktree for an exact-commit acceptance gate.
The runner explicitly selects the newly built image and initramfs, overriding
inherited guest-image paths, and records their hashes.

Defaults are 2 GiB guest RAM, two vCPUs, QEMU TCG, a 300-second build deadline,
120-second boot deadline, and 180-second execution deadline. A timed-out process
group is terminated, with SIGKILL after five seconds if needed. Allow additional
host RAM for compilation. The local audit host had 15 GiB RAM (about 8.7 GiB
available) and 88 GiB free disk; no kernel source build was needed. Hosted CI
uses a 25-minute job budget, including package installation.

## Evidence and gates

Each run writes `evidence.json`, `summary.md`, host/build/serial/validation/
extraction logs, and 14 CSVs on success. JSON includes exact Git SHA and dirty
status, host OS/architecture/kernel, kernel release/image/config/Module.symvers
hashes, module hash/vermagic, initramfs hash, compiler/QEMU versions, command exit
statuses, expected/observed counts, durations, and child resource usage.
`serial.log` includes the expanded QEMU command. Files remain under ignored
`build/`; historical benchmark evidence is preserved.

- M1_PASS: failure propagation regressions pass, including first/middle/final
  failure and available/unavailable device cases. Shell recipes preserve the
  executable's status; GNU make reports it and returns its own status 2.
- M2_PASS: fresh-clone host checks pass; the full protocol and CSVs are validated
  before extraction. Existing output artifacts are never overwritten.
- M3_LOCAL_PASS: fresh actual QEMU execution from a clean candidate, exact guest
  release/architecture match, 28 PASS results, 14 valid artifacts, final PASS,
  shutdown, and successful extraction.
- M3_HOSTED_PASS: the same conditions on GitHub-hosted CI at the exact PR head.
  CI records the event SHA separately because PR event SHA normally names a
  synthetic merge commit. The runtime job explicitly checks out the PR head.
- Overall M1_M3_PASS requires all four gates. Synthetic and historical evidence
  never satisfy either M3 gate.

CI installs matching minimal image and headers packages together, selects
an installed generic release, and requires its exact image and build tree.
Package versions are recorded in `packages.txt`; the runtime artifact captures
image and configuration hashes. Package selection is recorded rather than
frozen to a disappearing package revision. Reproducing bit-identical binaries
requires retaining those package versions externally. Actions are pinned to
reviewed commit SHAs, token permissions are read-only, checkout credentials are
not persisted, no secrets are passed, and untrusted PRs run on disposable hosted
runners. No KVM, privileged self-hosted runner, or external infrastructure is used.
CI uploads diagnostics with `if: always()` and fails on missing evidence.

## Baseline and review

Baseline: clean `main` at `6044af642718605797923a1ddcd2d399aa806afa`.
`make build` succeeded against 7.3.4 headers. `make test` returned 2 (BLOCKED,
no host device). The historical-log validator tests passed; they formerly
required ignored local logs. The initial QEMU boot of the historical image
passed validation, but was not candidate qualification.

Test-first evidence reproduced masked early/intermediate test failures and 32
accepted-invalid-input outcomes across the old validator/extractor. The new
host suite covers complete and CRLF serial logs, explicit failures, missing,
duplicate, mismatched and nested markers, missing tests/final/shutdown,
truncation, empty/header-only artifacts, malformed CSV, row counts, request IDs,
unsafe filenames, kernel diagnostics, timeouts, release mismatch, and synthetic
runtime rejection. Fixtures are generated from checked-in
`tests/fixtures/guest_log.py` and explicitly labeled synthetic.

A fresh independent read-only review examined failure propagation, shell/Python
robustness, CI permissions, reproducibility, and unchanged kernel lifetimes.
It found an inherited `INITRAMFS_IMAGE` could boot stale evidence. A complete
runner regression reproduced this, then passed after binding execution to the
new files. This test uses a fake external process and temporary repository;
it does not constitute actual QEMU evidence. Hardware performance and sanitizer
coverage were explicitly outside this review and M1–M3 scope.

The prequalification guest on Linux 7.3.4-1-cachyos passed 28 results and 14
artifacts in a 19.17-second total run. Its worktree was dirty, so the runner
correctly refused M3_LOCAL_PASS. Committed candidate results are recorded in
per-run evidence and the PR/CI artifacts, not inferred from this preliminary run.

Kernel memory safety remains source-reviewed: accepted commands hold client
references; close drops the file reference; worker completion frees commands;
completion reservations bound the ring; worker drain precedes module teardown.
No driver or UAPI changes were part of those historical milestones. At the time,
sanitizers and forced allocation failures had not yet been run; the later M5
campaign and its limitations are recorded in [qualification](qualification.md).

## M4 concurrency and fault-handling qualification

M4 preserves the M1–M3 historical baseline (28 existing result markers and 14
CSV artifacts) and adds one strict `test_copy_fault` result. The existing
`test_concurrent` marker now covers 30 deterministic shared-descriptor stress
trials, concurrent submitters and readers, per-trial accepted/completed ID
accounting, an independent client, duplicate-FD lifetime, and queue recovery.
`test_saturation` reports its accepted, rejected, recovered, and close-pending
counts. `docs/concurrency-ownership.md` records the ownership and copy semantics.

The runtime runner records `M4_4_LOCAL_PASS` or `M4_4_HOSTED_PASS` only after the
full 29-result/14-artifact protocol, exact kernel identity, clean candidate, and
successful extraction. Evidence includes parsed concurrency/copy/saturation
counters, per-artifact hashes, and the available fault-injection configuration.
Hosted qualification must use the exact PR head SHA.
Fault injection is separately gated: if the guest kernel omits
`CONFIG_FAULT_INJECTION`, the decision is `M4_3_BLOCKED`, not an overall M4 pass.
