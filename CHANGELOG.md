# Changelog

## Proposed v1.0.0 — unpublished

- Educational software-only Linux character driver with synchronous checked add, bounded asynchronous submission, one worker, and per-open completion rings.
- Blocking/nonblocking reads, poll readiness, fixed-width native/compat32 ioctl ABI, reference-counted close, and queue recovery tests.
- Exact-commit ordinary and Kernel A KASAN/UBSAN/lockdep QEMU qualification, targeted client/command allocation failures, and reproducible benchmark CSVs.
- M5 closed with owner-accepted limitations. Strict KCSAN remains FAIL; initialization rollback injection BLOCKED; deliberate KASAN/UBSAN detector self-tests NOT_RUN.
- Prepared corresponding-source and evidence release assets; neither the tag nor release is published.

Detailed evidence and release instructions: [v1.0.0 notes](docs/release-notes-v1.0.0.md) and [release checklist](docs/release-checklist.md).
