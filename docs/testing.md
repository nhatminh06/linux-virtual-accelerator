# Testing

For the current hosted result and accepted limitations, use the
[qualification matrix](qualification.md). Dated 2026-11 results below are
historical and do not describe the current candidate.

Host compile checks build userspace with `-Wall -Wextra -Werror` and build the
module through kbuild. Runtime testing is guest-only.

| Test | Coverage |
|---|---|
| `test_basic` | positive, negative, zero, signed overflow |
| `test_async` | nonblocking empty read, multiple IDs/results, poll readiness |
| `test_concurrent` | 30 seeded trials by default; four submitters/readers share one descriptor while a separate client completes independently; exact IDs/results, no duplicate or missing completions, duplicate-FD lifetime, and accounting. `CONCURRENCY_TRIALS` selects a reproducible count; Kernel B requires at least 100. |
| `test_copy_fault` | protected invalid completion destination returns `EFAULT`; retry delivers the retained completion exactly once |
| `test_invalid` | invalid submit/synchronous ioctl pointers, invalid operation/read size, interrupted blocking read, close with work |
| `test_saturation` | deterministic `EAGAIN`, recovery, close with 64 pending requests |
| `test_compat32` | 32-bit layouts, sync/async compat ioctls, invalid commands, and overflow on a 64-bit kernel |

The static guest PID 1 performs load/test/unload, delayed saturation testing, 20
additional load/unload cycles, benchmarks, serial artifact export, and poweroff.
The 2026-11-07 historical audit run produced 27 PASS markers and zero FAIL markers. KASAN, KCSAN,
UBSAN, lockdep, debug-atomic-sleep, and debug-list were not enabled in the
installed guest kernel; the serial log contained no kernel BUG, WARNING, Oops,
or panic during the successful run.

The guest runner reloads the module with the test-only `worker_delay_ms=20`
parameter for `test_saturation`; normal and benchmark runs use the zero default.
`scripts/validate-guest-log.sh` requires the exact 29-result marker set emitted
by the guest harness, including 12 benchmark markers, and rejects missing or
duplicate results, missing artifacts, guest failures, kernel diagnostics, and
incomplete shutdown. `tests/test_validate_guest_log.sh` checks those failure
cases against deterministic synthetic output by default; pass a real serial log as
an optional argument. Synthetic input proves harness behavior only.

The 2026-11-09 final run added a static i386 musl test. The 64-bit guest had
`CONFIG_COMPAT=y` and `CONFIG_IA32_EMULATION=y`; the binary was verified as
ELF32 before boot and passed both ioctl paths at runtime. All 28 baseline orchestration
markers passed in that historical campaign; M4 later added one explicit copy-fault
marker, producing the current 29-result protocol and 14 artifact paths.

## Reproducible host and runtime checks

Run `make host-test` from a fresh clone; it requires make, Python 3, Bash, and a
C compiler for runner identity queries, but no kernel module or historical logs.
`make check` runs these regressions plus dependency checks. The host suite tests
real Makefile failure propagation, complete serial/CSV validation, extraction,
boot/execution deadlines, and evidence capture using a controlled external
process. The controlled process is not driver runtime evidence.

See [runtime qualification](runtime-validation.md) for local and hosted commands,
resource budgets, evidence files, and the separate acceptance gates.
