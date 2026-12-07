# Reproducible Runtime Validation Implementation Plan

> Use Superpowers executing-plans inline; request one fresh independent review before publication.

**Goal:** Qualify M1–M3 without changing driver behavior or its ABI.
**Architecture:** Preserve the guest suite; make host checks deterministic, validate the complete serial protocol before extraction, and run the same bounded QEMU qualification locally and in CI.
**Tech stack:** GNU make, Bash, Python standard library, existing C guest init, QEMU TCG, Ubuntu packaged kernel/image headers.
**Spec:** User-supplied “Linux Virtual Accelerator — M1–M3: Reproducible Runtime Validation”.

## Constraints and review focus

No new operations, dependencies in project package manifests, host module loading, sanitizer campaigns, or large committed artifacts. Preserve historical evidence. Synthetic input cannot establish a runtime gate. Hosted PASS requires the exact candidate SHA.

Review failure status across nested make, malformed/truncated serial protocols, CSV integrity, image/header mismatch, bounded QEMU shutdown, and untrusted PR CI permissions. Use an existing matching distro kernel locally and a matching Ubuntu image/header package pair in hosted CI; record identities and hashes.

## Task 1 — M1 failure propagation

- [x] Add subprocess regression tests exercising real Makefiles with temporary test executables: success, first/middle/final failure, nested make failure, missing device, available device with failing test.
- [x] Observe failures against baseline; make the test loop exit with the failed executable status. Separate the root device precondition from test execution.
- [x] Run regressions; record GNU make's own exit-2 behavior separately from recipe child status.

## Task 2 — M2 self-contained protocol validation

- [x] Add explicitly synthetic complete fixture; run existing validator against it.
- [x] Add negative regressions for missing/duplicate/mismatched/nested markers, missing tests, explicit failure, truncation, empty and malformed CSV, row counts, and unsafe names.
- [x] Observe rejected-input tests fail against baseline. Share protocol validation between validator and extractor; preserve real serial log support.
- [x] Run through `make host-test` and validate historical real logs separately.

## Task 3 — M3 bounded runtime and evidence

- [x] Add tests for boot/execution timeout, failed validation, image/release mismatch, and successful evidence capture using a controlled external QEMU process. These are harness tests, not runtime evidence.
- [x] Add bounded runner with serial log, commands/statuses, identity and timing evidence; guest uname must match module build release. Record image/module/config/toolchain hashes and host resources.
- [x] Extend least-privilege CI with matching packaged kernel/image headers, static native/i386 compilers, explicit job/boot/execution timeouts, TCG, and always-upload diagnostics.
- [x] Run a fresh local build and actual QEMU suite. Preserve all outputs under ignored build paths.
- [x] Independent review, security review, full host checks and diff check.
- [ ] Commit, qualify exact candidate locally, push feature branch, create focused PR, inspect hosted run at exact head. Stop at M3.

## Baseline

Clean main at `6044af642718605797923a1ddcd2d399aa806afa`. `make test` reports BLOCKED without /dev/vaccel (exit 2); no host module loading attempted. Historical-log validator regressions pass but depend on ignored artifacts. Build succeeds against installed 7.3.4 kernel headers. Existing CI only compiles. Baseline QEMU uses historical 7.2.11 image/initramfs, separately from current build; this is not candidate qualification.

## Decisions

User authorization covers implementation and publication; execute inline without a separate plan approval pause. Install reviewed skill text, not remote executable hooks. A fresh independent reviewer checks the whole change. GNU make maps recipe errors to exit 2; preserve the executable status in the recipe and diagnostics without claiming make returns arbitrary child codes.

Final review: fixed stale inherited INITRAMFS_IMAGE selection — complete runner regression RED→GREEN; full suite 14/14 plus shell validator regressions. No deferred minor findings. Hardware performance and sanitizers remain outside M1–M3.
