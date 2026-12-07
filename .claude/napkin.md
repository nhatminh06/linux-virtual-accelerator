# Napkin Runbook

## Curation rules
Keep high-value repeatable guidance, dated with explicit actions; at most ten items per category.

## Execution and validation
1. **[2026-12-06] Evidence gates are distinct.**
   Do instead: label synthetic, local QEMU, and hosted exact-commit evidence separately; never promote compile checks or historical logs into candidate runtime PASS.
2. **[2026-12-06] Current headers do not qualify an old initramfs.**
   Do instead: rebuild the module and guest from matching image/headers, record hashes, and compare the guest's reported release.

## Shell and tool reliability
1. **[2026-12-06] GNU make wraps recipe failures.**
   Do instead: preserve the executable status inside the shell recipe and assert make reports it; expect make itself to exit 2.
2. **[2026-12-06] Sandbox network errors can resemble expired authentication.**
   Do instead: verify authentication with approved network access before reporting credentials invalid; do not expose tokens.
3. **[2026-12-06] Upstream skill paths change.**
   Do instead: inspect the pinned checkout's README and manifest rather than assume old Codex install paths still exist.

3. **[2026-12-06] Inherited QEMU overrides can misidentify evidence.**
   Do instead: bind qualification to the newly built image and initramfs explicitly; hash the exact booted files and reject stale overrides.

## Domain guardrails
1. **[2026-12-06] Experimental modules belong in guests.**
   Do instead: run QEMU TCG; never load vaccel into the host. Keep the existing ABI and queue ownership intact during M1–M3.
