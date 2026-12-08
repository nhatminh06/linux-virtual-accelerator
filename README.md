# Linux Virtual Accelerator

An educational, software-only Linux character driver that models an accelerator
control path. It is not a GPU driver, CUDA implementation, or physical accelerator.
`/dev/vaccel` supports a
synchronous add ioctl and bounded asynchronous submission with per-open
completions, blocking/nonblocking `read(2)`, and `poll(2)`.

```mermaid
flowchart LR
    A[Client A fd] -->|submit ioctl| Q[Global 64-command FIFO]
    B[Client B fd] -->|submit ioctl| Q
    Q --> W[Single kernel worker]
    W --> RA[Client A completion ring]
    W --> RB[Client B completion ring]
    RA -->|read / poll| A
    RB -->|read / poll| B
```

Each open file description owns a completion ring and client reference. Accepted
commands reserve a ring slot and hold that reference through worker completion;
close discards pending results safely. The client mutex protects each ring and
its ownership accounting; a spinlock protects the shared FIFO. The worker drops
the FIFO lock before taking a client mutex. [Architecture](docs/architecture.md)
and [ownership details](docs/concurrency-ownership.md) explain the lifecycle.

## Build and use

Requirements are GNU make, a C compiler, and a configured kernel build tree.
The module must be built against the exact kernel that will run it.

```sh
./scripts/check-dependencies.sh
make build KDIR=/path/to/guest-kernel-build
# For a kernel built with Clang:
make build KDIR=/path/to/guest-kernel-build KBUILD_FLAGS=LLVM=1
```

Never load this experimental module on the host. In an isolated guest:

```sh
insmod driver/vaccel.ko
./userspace/vaccel_client sync 10 20
./userspace/vaccel_client async 10 20
make guest-test
rmmod vaccel
```

Both client commands print `30`. Overflow returns `ERANGE`; invalid asynchronous
operations return `EINVAL`; a full global queue or a client's 64-command
outstanding limit returns `EAGAIN`. Reads require a buffer whose size is a
positive multiple of the 32-byte completion record.

## QEMU workflow

Provide a bootable x86 kernel image and its exact build tree. The guest builder
packages a static PID 1, module, tests, and benchmarks; it never loads anything
into the host kernel. On x86-64-v4 hosts, use the project-local baseline musl
toolchain because QEMU TCG cannot execute the host's AVX-512 glibc startup code.

```sh
GUEST_CC="$(./scripts/build-musl.sh)"
COMPAT_CC="$(MUSL_ARCH=i386 ./scripts/build-musl.sh)"
KDIR=/path/to/linux-build KERNEL_IMAGE=/path/to/matching/vmlinuz \
  GUEST_CC="$GUEST_CC" COMPAT_CC="$COMPAT_CC" ./scripts/build-guest.sh
QEMU_APPEND=ignore_loglevel ./scripts/run-qemu.sh > build/guest/qemu.log 2>&1
./scripts/validate-guest-log.sh build/guest/qemu.log
./scripts/extract-guest-results.py build/guest/qemu.log benchmarks/results/run
```

The static PID 1 runs seven native/compat tests, reloads the module 20 times, benchmarks four
queue depths and two concurrent clients, emits artifacts over serial, and powers
off. `scripts/run-qemu.sh` accepts
`GUEST_BUILD_DIR`, `KERNEL_IMAGE`, `INITRAMFS_IMAGE`, `QEMU_MEMORY`, `QEMU_SMP`,
`QEMU_CPU`, and `QEMU_APPEND`.

## Tests and benchmarks

- `make host-test`: self-contained synthetic harness and failure-propagation regressions.
- `make build`: module, userspace programs, and test compile checks.
- `make test`: runtime tests only when `/dev/vaccel` exists; otherwise BLOCKED.
- `make guest-test`: interactive-guest test helper; the automated init runs seven tests.
- `make bench`: write raw CSV and print p50/p95/p99 summaries.

The benchmark uses `CLOCK_MONOTONIC`, discards 100 warmups, and reports
end-to-end round-trip latency. Its synchronous boundary is ioctl entry through
return; asynchronous is submission immediately followed by completion read.
Run independent benchmark processes to measure multiple clients. QEMU numbers
measure this virtual control path, not physical GPU performance.

The CI runtime job builds a matching Ubuntu kernel/module pair and runs the suite
under bounded QEMU TCG. It uploads logs and evidence even when qualification
fails. See [reproducible runtime qualification](docs/runtime-validation.md).

## Qualified main candidate

Commit `45623d9e33c0f74e564d1655c1691f686061ebfb` passed ordinary and
instrumented hosted QEMU runs: 29/29 result markers, 14/14 CSVs, and 30
concurrency trials with 1,920/1,920 exactly-once shared completions in each.
The instrumented run verified KASAN, UBSAN module references, active lockdep,
and both allocation-failure scenarios. **M5 is closed with owner-accepted
limitations**: strict KCSAN remains FAIL, initialization rollback injection is
BLOCKED, and deliberate sanitizer detector self-tests are NOT_RUN. See the
[current qualification matrix](docs/qualification.md) and [historical record](docs/validation.md).

The final ordinary campaign's median async p50 was 67.8 µs at depth 1 and
615.1 µs at depth 32; median throughput was 12,712 and 26,265 commands/s.
These QEMU TCG figures measure a virtual control path. [Raw CSVs, trial ranges,
and plots](docs/performance.md) are available for review.

CI runs ordinary build/runtime checks on pull requests and merged `main`; the
separate pinned Kernel A instrumented workflow runs manually or weekly. It is
not an ordinary PR gate. Both upload evidence and failure diagnostics.

## Design documentation

- [Architecture](docs/architecture.md)
- [Concurrency and ownership](docs/concurrency.md)
- [Testing](docs/testing.md)
- [Validation record](docs/validation.md)
- [Current qualification and evidence manifest](docs/qualification.md)
- [Independent audit](docs/audit-summary.md)
- [Final release audit](docs/release-audit.md)
- [Performance](docs/performance.md)
- [Limitations](docs/limitations.md)
- [Learning guide](docs/learning-guide.md)
- [Four-minute evidence demo](docs/demo.md)
- [Proposed v1.0.0 release notes](docs/release-notes-v1.0.0.md)

## License

Project-owned files are covered by the [MIT License](LICENSE), except
`driver/vaccel.c`, which is dual-licensed MIT or GPL-2.0-only as its SPDX line
states. The committed Linux 6.12.92 Kernel A binary and matching build
metadata are upstream Linux material under the kernel's GPLv2 terms, **not**
the project's MIT license. See [source and redistribution details](docs/kernel-source.md).
