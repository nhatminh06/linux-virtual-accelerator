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
