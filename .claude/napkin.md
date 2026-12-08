# Napkin Runbook

## Curation rules
Keep high-value repeatable guidance, dated with explicit actions; at most ten items per category.

## Execution and validation
1. **[2026-12-07] Attribute KCSAN reports to exact memory accesses before classifying them.**
   Do instead: symbolize both PCs against matching vmlinux, map the shared address to a member/offset, compare CPU/task contexts and synchronization contract, then inspect the exact upstream correction.
2. **[2026-12-06] Evidence gates are distinct.**
   Do instead: label synthetic, local QEMU, and hosted exact-commit evidence separately; never promote compile checks or historical logs into candidate runtime PASS.
3. **[2026-12-06] Current headers do not qualify an old initramfs.**
   Do instead: rebuild the module and guest from matching image/headers, record hashes, and compare the guest's reported release.
4. **[2026-12-06] PID 1 cannot self-attest boot-only KASAN state.**
   Do instead: emit a KASAN-required marker and have the host validator confirm the kernel boot record and instrumented module.
5. **[2026-12-07] Reusing a log path can erase a failed attempt.**
   Do instead: assign each run a fresh evidence path before launching it; if an overwrite occurs, disclose the loss and retain a factual summary.
6. **[2026-12-07] Hosted Actions artifacts expire.**
   Do instead: verify archive SHA256 and internal CSV/log hashes, preserve both ZIPs outside disposable worktrees, and commit small raw benchmark CSVs when public reproduction needs them.
7. **[2026-12-08] A kernel binary needs source packaging beyond a URL.**
   Do instead: verify the exact upstream archive and config, distinguish patched experiments, prepare source/build/license material with SHA256SUMS, and publish source alongside any binary release asset.

## Shell and tool reliability
1. **[2026-12-06] GNU make wraps recipe failures.**
   Do instead: preserve the executable status inside the shell recipe and assert make reports it; expect make itself to exit 2.
2. **[2026-12-07] Kernel timeconst builds require genuine bc.**
   Do instead: verify the GNU bc release signature and binary version, then let Kbuild generate timeconst.h from the source recipe; don't substitute a cached header.
3. **[2026-12-06] Sandbox network errors can resemble expired authentication.**
   Do instead: retry authorized GitHub operations with approved network access before diagnosing credentials; never expose tokens.
4. **[2026-12-06] Upstream skill paths change.**
   Do instead: inspect the pinned checkout's README and manifest rather than assume old Codex install paths exist.
5. **[2026-12-06] Inherited QEMU overrides can misidentify evidence.**
   Do instead: bind qualification to the newly built image and initramfs explicitly; hash the exact booted files and reject stale overrides.
6. **[2026-12-06] Root `.git` can be mounted read-only.**
   Do instead: use a writable isolated clone in `/tmp` for branch work; never force writes into protected Git metadata.
7. **[2026-12-06] Shared pollers can race on the last completion.**
   Do instead: after a bounded poll timeout, recheck the shared completion count before declaring a stall.
8. **[2026-12-07] GitHub Actions upload-artifact excludes dotfiles by default.**
   Do instead: copy required resolved `.config` files to a visible artifact name and list that path explicitly; avoid broad hidden-file upload globs.

## Domain guardrails
1. **[2026-12-06] Character-device streams must not use unused file offsets.**
   Do instead: call `stream_open()` for positionless read/write operations so concurrent calls do not race on meaningless `f_pos` state.
2. **[2026-12-06] Experimental modules belong in guests.**
   Do instead: run QEMU TCG; never load vaccel into the host. Preserve ABI and queue ownership unless a failing test proves a defect.
3. **[2026-12-06] GFP_KERNEL failslab needs wait-allocation injection enabled.**
   Do instead: set `ignore-gfp-wait=N` only in the disposable guest, then restore it immediately after bounded injection.
4. **[2026-12-06] KCSAN runtime statistics live in one debugfs file.**
   Do instead: parse `/sys/kernel/debug/kcsan` as key/value text and capture it before/after workload; don't treat it as a directory.
5. **[2026-12-06] QEMU TCG warnings can precede guest serial output.**
   Do instead: exempt only the exact recognized CPUID feature-warning lines; keep kernel WARNING detection enabled.
6. **[2026-12-07] Fault validators must accept every required guest identity marker.**
   Do instead: keep a real-profile marker in fixtures and reject missing, duplicate, or unsupported profiles.
