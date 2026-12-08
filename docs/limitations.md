# Limitations

- Only signed 32-bit addition is implemented; this keeps attention on driver
  mechanics rather than fake accelerator math.
- Capacity is fixed at 64 globally and 64 outstanding commands per client.
- Request IDs are unique only within one module load and theoretically wrap.
- There is one worker, so execution is FIFO and intentionally serialized.
- No cancellation ioctl exists. Close safely discards eventual completions.
- The benchmark supports queue depths through 64; use parallel processes for
  multi-client contention measurements.
- No mmap interface is included. Proving page/VMA lifetime would add substantial
  complexity without improving the core queue and ownership lesson.
- The ordinary distro guest has no KASAN, UBSAN, lockdep, or fault-injection
  coverage. The separate Linux 6.12.92 Kernel A workload passed KASAN, UBSAN
  module-symbol, lockdep, and two allocation-failure checks. Strict KCSAN still
  **FAILS** on a documented pre-module boot report; initialization rollback
  injection is **BLOCKED**; deliberate KASAN/UBSAN detector self-tests are
  **NOT_RUN**. See [qualification](qualification.md). Host loading is unsupported.
- The 32-bit compat path is runtime-tested on x86 only; other compat
  architectures are outside this project's validation scope.
