# Portfolio and recruiter copy

**Suggested GitHub description:** Educational Linux character driver modeling an asynchronous accelerator control path, with QEMU qualification, fault injection, and reproducible benchmarks.

**Suggested topics:** `linux-kernel`, `kernel-module`, `character-device`, `concurrency`, `qemu`, `fault-injection`, `systems-programming`, `benchmarking`.

**Portfolio description:** Built a software-only Linux misc driver to study how an accelerator-style request path handles asynchronous work safely. A 64-entry global FIFO feeds one kernel worker; each open file description owns its completion ring. The project covers ioctl ABI design, poll/read semantics, mutex and spinlock ordering, reference-counted lifetime, 32-bit compatibility, targeted allocation failures, and exact-commit QEMU evidence. Both qualified hosted campaigns passed 29/29 runtime markers, 14/14 benchmark artifacts, and 30 concurrency trials with 1,920/1,920 exactly-once shared completions. The final ordinary benchmark shows a real throughput/latency tradeoff: depth 1 had median async p50 67.839 µs and 12,712 commands/s; depth 32 had 615.073 µs and 26,265 commands/s; depth 64 had 1,233.970 µs and 25,936 commands/s. These are virtual software-path measurements, not GPU performance.

## Resume bullets

- Designed a Linux character driver with a bounded 64-entry FIFO, per-client completion rings, poll/read support, checked arithmetic, and reference-counted close/unload behavior.
- Built reproducible QEMU validation covering native and compat32 ABI tests, 20 repeated module reloads, 30 seeded concurrency trials, and 1,920 exactly-once shared completions per qualified campaign.
- Added two targeted failslab recovery scenarios and evidence validators; qualified 29/29 runtime checks and 14/14 CSV artifacts in ordinary and KASAN/UBSAN/lockdep hosted campaigns, while documenting failed and blocked gates explicitly.

## Engineering decisions and interview explanations

| Decision or difficulty | Explanation |
|---|---|
| Per-client ring plus one global worker | Client results stay isolated while one FIFO makes scheduling and teardown easy to inspect. It deliberately models control flow, not parallel compute hardware. |
| Reserve completion capacity at admission | A pending command already owns its future ring slot, so the worker cannot overrun a ring. Close marks the client closing; the worker then discards the result and releases its reference. |
| Mutex before spinlock | Submit briefly nests the client mutex then FIFO spinlock. The worker drops the spinlock before taking a client mutex, avoiding the reverse nested order and sleeping under a spinlock. |
| Named fault stack attribution | Optimized GCC initially inlined the command submit frame. PR #8 retained a named `vaccel_submit` frame, so the fault validator can reject unrelated allocations without relying on an instruction offset. |
| Honest sanitizer limits | The KASAN/UBSAN/lockdep workload and both allocation failures passed. Strict KCSAN remains FAIL on a documented pre-module boot report; initialization rollback injection is BLOCKED; deliberate detector self-tests are NOT_RUN. The owner's scoped acceptance permits M5 closure without changing these outcomes. |
| CI size and time | PR #9 cut ordinary runtime package archives from 933 MB in [pre-change run 47882147916](https://github.com/nhatminh06/linux-virtual-accelerator/actions/runs/47882147916) to 110 MB in [final run 47890716629](https://github.com/nhatminh06/linux-virtual-accelerator/actions/runs/47890716629), about **88.2% less**, while preserving matching kernel image/headers and qualification coverage. Hosted network speed varied, so this is a package-volume comparison, not a causal runtime-speedup claim. |

**Relevant skills:** Linux kernel APIs and Kbuild; C and fixed-width UAPI design; spinlocks, mutexes, wait queues, and krefs; QEMU TCG; cross-ABI testing; Python/shell evidence validation; GitHub Actions; benchmarking and technical documentation.

This copy describes an educational software-only driver. It does not claim a physical accelerator, CUDA, GPU driver, hardware speedup, production-ready module, or universal race freedom. See [qualification](qualification.md), [audit](release-audit.md), and [performance](performance.md) for the evidence and limits.
