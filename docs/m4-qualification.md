# M4 qualification record

## Baseline dependency

M4 is based on M1–M3 candidate
`3ce203b7678d4b47bab779cc4f581e2eccb75a46`. PR #1 is open and unmerged on
`feat/reproducible-runtime-validation`; its hosted run recorded 28/28 results
and 14/14 artifacts. The retained hosted serial log SHA-256 is
`583d40414cd839dc0106c29881d8a85ccf6cbbeb7b8d358eb98284635c77a9ae`, and its
evidence JSON SHA-256 is
`35abaa0f8bab0a2c8d66a5e7a2cd9b3f5f351f99f2f6a7cb869be95291f5405d`. M4 is a
stacked change and must not merge before PR #1.

## Scope and gates

- **M4_0_PASS:** Reviewed the existing client/command/completion ownership,
  lock order, wait queues, rollback, and user-copy behavior; the model is in
  [concurrency-ownership.md](concurrency-ownership.md). Driver and UAPI remain
  unchanged.
- **M4_1:** The guest test uses four submitters and four readers on one open
  description for 30 fixed-seed trials, 64 accepted requests per trial, one
  independent client per trial, completion accounting, saturation/recovery,
  duplicate-FD close, and final close with pending work. All polls and submit
  retries are bounded.
- **M4_2:** Tests cover invalid submit and sync ioctl pointers, undersized reads,
  inaccessible completion memory, retained completion after `EFAULT`, exactly
  one successful retry, and a later successful request.
- **M4_3_BLOCKED:** The available Linux 7.3.4-1-cachyos guest config has
  `CONFIG_DEBUG_FS=y` and `CONFIG_FUNCTION_ERROR_INJECTION=y`, but
  `CONFIG_FAULT_INJECTION` is unset. The generic failslab/fail_page_alloc
  controls are therefore unavailable. No fault injection was run on the host.
  See [m5-fault-injection.md](m5-fault-injection.md) for the bounded guest-only
  procedure.
- **M4_4_LOCAL / M4_4_HOSTED:** Qualification must use a clean commit and the
  runner in `scripts/runtime-validation.py`. It records the exact commit, kernel
  and tool identities, 29 result markers, 14 CSV artifacts, hashes, durations,
  command statuses, resource use, and kernel diagnostic scan in `evidence.json`.
  The hosted job checks the PR head SHA and uploads evidence even when it fails.

## Pre-commit runtime check

A real QEMU TCG run of the expanded suite passed before the final commit, so it
is a debugging check and does not qualify the candidate SHA. It reported 29/29
result markers, 14/14 artifacts, no detected kernel diagnostics, and a final
poweroff. The shared-descriptor test completed 30 trials: 1,920 shared requests,
30 independent-client requests, 30 recovery requests, and one duplicate-FD
lifetime request, all completed exactly once; zero rejects occurred in that
stress workload. The separate saturation test accepted 65 total requests,
rejected once at capacity, recovered once, and closed with 64 pending requests.

The exact candidate's local and hosted outcomes, commit SHA, kernel identity,
artifact digests, and run durations are recorded in the corresponding runner
`evidence.json` and CI artifact. Pre-commit logs and synthetic fixtures are not
candidate evidence. The overall M4 decision remains **PARTIAL** while M4_3 is
blocked by the available guest kernel configuration.
