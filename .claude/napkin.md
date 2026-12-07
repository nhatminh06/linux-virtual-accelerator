# Napkin Runbook

## Curation rules
Keep high-value repeatable guidance, dated with explicit actions; at most ten items per category.

## Execution and validation
1. **[2026-12-06] Strict KCSAN reports can originate in kernel seqcount paths.**
   Do instead: preserve the raw log, symbolize both accesses, inspect the LKMM/seqcount contract, and keep the clean gate failed until reviewed; never whitelist it by subsystem.
2. **[2026-12-06] Evidence gates are distinct.**
   Do instead: label synthetic, local QEMU, and hosted exact-commit evidence separately; never promote compile checks or historical logs into candidate runtime PASS.
3. **[2026-12-06] Current headers do not qualify an old initramfs.**
   Do instead: rebuild the module and guest from matching image/headers, record hashes, and compare the guest's reported release.

## Shell and tool reliability
1. **[2026-12-06] GNU make wraps recipe failures.**
   Do instead: preserve the executable status inside the shell recipe and assert make reports it; expect make itself to exit 2.
2. **[2026-12-06] Sandbox network errors can resemble expired authentication.**
   Do instead: verify authentication with approved network access before reporting credentials invalid; do not expose tokens.
3. **[2026-12-06] Upstream skill paths change.**
   Do instead: inspect the pinned checkout's README and manifest rather than assume old Codex install paths still exist.
4. **[2026-12-06] Inherited QEMU overrides can misidentify evidence.**
   Do instead: bind qualification to the newly built image and initramfs explicitly; hash the exact booted files and reject stale overrides.

5. **[2026-12-06] Root `.git` can be mounted read-only.**
   Do instead: use a writable isolated clone in `/tmp` for branch work; never force writes into protected Git metadata.
6. **[2026-12-06] Shared pollers can race on the last completion.**
   Do instead: after a bounded poll timeout, recheck the shared completion count before declaring a stall.
7. **[2026-12-06] Kernel Kconfig can select KCSAN without a host `bc`.**
   Do instead: use an existing verified `timeconst.h` only when source tree and `CONFIG_HZ` match exactly; record the workaround and don't alter system packages or source.
8. **[2026-12-06] PID 1 cannot self-attest boot-only KASAN state.**
   Do instead: emit a KASAN-required marker and have the host validator confirm the kernel boot record and instrumented module.

## Domain guardrails
1. **[2026-12-06] Experimental modules belong in guests.**
   Do instead: run QEMU TCG; never load vaccel into the host. Keep the existing ABI and queue ownership intact during qualification unless a failing test proves a defect.
2. **[2026-12-06] GFP_KERNEL failslab needs wait-allocation injection enabled.**
   Do instead: set `ignore-gfp-wait=N` only in the disposable guest, then restore it immediately after the bounded injection.
3. **[2026-12-06] QEMU TCG warnings can precede guest serial output.**
   Do instead: exempt only the exact recognized legacy/current CPUID feature-warning lines; keep kernel WARNING detection enabled.
4. **[2026-12-06] Character-device read streams must not use unused file offsets.**
   Do instead: call `stream_open()` when read/write operations are positionless, so concurrent operations don't race on meaningless `f_pos` state.
5. **[2026-12-06] KCSAN runtime statistics live in one debugfs file.**
   Do instead: parse `/sys/kernel/debug/kcsan` as key/value text and capture it before/after workload; don't treat it as a directory.
