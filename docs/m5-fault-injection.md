# M5 guest-only fault-injection procedure

M4 inspected the available Linux 7.3.4-1-cachyos guest config. It has
`CONFIG_DEBUG_FS=y` and `CONFIG_FUNCTION_ERROR_INJECTION=y`, but
`CONFIG_FAULT_INJECTION` is unset. Consequently failslab and fail_page_alloc
controls are not available, and M4 cannot claim targeted allocation-failure
coverage. No host fault injection was enabled.

## Paths worth targeting

Source inspection found two dynamic allocations: `kzalloc` for each client in
`vaccel_open`, and `kmalloc` for each command in `vaccel_submit`. The completion
ring is embedded in the client and has no separate allocation. Worker creation
uses `kthread_run`; partial registration failure calls `kthread_stop`.
Use only injection points confirmed by the selected kernel's config and
allowlist. Do not report unrelated guest allocation failures as driver coverage.

## Disposable guest checklist

1. Build a disposable guest kernel with `CONFIG_FAULT_INJECTION`,
   `CONFIG_FAULT_INJECTION_DEBUG_FS`, `CONFIG_FAILSLAB`, and (for separate page
   allocation tests) `CONFIG_FAIL_PAGE_ALLOC`. Keep the exact `.config`, image,
   `Module.symvers`, compiler identity, and kernel release with the evidence.
2. Boot only that image in QEMU TCG. Mount debugfs inside the guest, verify the
   expected `failslab` controls exist, and leave the host untouched.
3. Run one target operation per fresh guest or module cycle. Use the documented
   failslab controls with task filtering, a bounded one-failure budget, and an
   explicit operation count. First prove the fault counter increments for the
   intended call; otherwise the case is not exercised.
4. For client allocation, inject only around a fresh `open`; require `open` to
   return `ENOMEM`, then disable injection and verify normal open/submit/read/
   close and unload/reload.
5. For command allocation, keep a client open, inject around one `SUBMIT`; require
   `ENOMEM`, no completion or capacity leak, then disable injection and verify a
   subsequent request completes exactly once.
6. Record the injection counters, errno, absence of partial state, recovery
   result, kernel log, and module lifecycle. Reject any run that cannot prove
   which allocation was failed.
7. Test worker startup and `misc_register` rollback only if the selected kernel
   provides a documented, explicitly allowlisted function-injection point for
   the exact call path. Do not infer coverage from failslab or inject broadly.

M5 should run each case in a fresh, disposable guest, preserve logs even on
failure, and keep fault-injection results separate from ordinary QEMU runtime
qualification. No sanitizer campaign is implied by this procedure.

## Linux 6.12.92 Kernel A execution

The first successful Kernel A build had task filtering and failslab but lacked
`CONFIG_FAULT_INJECTION_STACKTRACE_FILTER`; its debugfs `require-start` and
`require-end` files were absent. That build is preserved. Kernel A was
incrementally rebuilt with only that diagnostic option enabled so allocation
tests could require the caller stack to enter the loaded `vaccel` module.

Each scenario runs in its own disposable QEMU guest. The guest sets
`failslab/task-filter=Y`, marks only the test process through
`/proc/self/make-it-fail`, constrains the stack to the loaded module's `.text`
through `.data`, sets `ignore-gfp-wait=N` for the driver's `GFP_KERNEL`
allocations, and configures probability 100 with `times=1`. It disables
probability and task filtering and restores `ignore-gfp-wait=Y` before recovery.
The serial validator requires one failslab trace naming the expected driver
path, the expected errno and request accounting, active lockdep before and
after, recovery, lifecycle, and clean shutdown. A failure without target stack
attribution is rejected.

**Historical pre-PR #8 build:** optimized GCC inlined `vaccel_submit` into
`vaccel_ioctl`; the then-current validator accepted an observed
`vaccel_ioctl+0x140/0x600 [vaccel]` offset after `objdump` attribution. That
compiler-dependent offset is no longer accepted. The qualified driver marks
`vaccel_submit` `noinline __noclone`, and the current fault validator requires
a named `vaccel_submit+0x…` stack frame for command allocation failure. The
client case continues to require `vaccel_open+0x…`.

For command allocation, the guest verifies the failed submit returns `ENOMEM`
with no completion, admits all 64 queue slots after injection is disabled,
rejects a 65th outstanding submission with `EAGAIN`, drains all 64 exactly
once, then completes one more request exactly once. The worker delay is used
only to hold the queue full during that bounded test.

The configured fail-function list does not allow direct injection into
`kthread_run`, `kthread_create_on_node`, or `misc_register`. Module stack
filtering cannot be configured before the module's load-time memory range
exists, so allocation failures during module initialization cannot currently be
attributed narrowly enough. Keep initialization rollback unqualified unless a
future supported target can prove that exact path.
