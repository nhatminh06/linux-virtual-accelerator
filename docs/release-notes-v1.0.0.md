# Proposed v1.0.0 release notes — unpublished

Linux Virtual Accelerator is an educational, software-only Linux character driver that models an accelerator control path. It has no physical accelerator, GPU, CUDA, DMA, or PCIe device. `/dev/vaccel` supports a checked synchronous add ioctl and bounded asynchronous submissions through a 64-entry global FIFO, one kernel worker, and per-open completion rings. Clients use blocking/nonblocking `read(2)` and `poll(2)`; the fixed-width ABI is exercised by native and compat32 tests.

**Verified executable:** `45623d9e33c0f74e564d1655c1691f686061ebfb`. M6-B merged at `db24c38a80e8bf542bc30b22c5096f45ab4be4d1` with no executable-input changes. The exact v1.0.0 release commit and tag will be chosen only after the M7 PR is reviewed and merged.

## Qualification and performance

The [final ordinary run](https://github.com/nhatminh06/linux-virtual-accelerator/actions/runs/47890716629) and [final instrumented run](https://github.com/nhatminh06/linux-virtual-accelerator/actions/runs/47892997488) each passed 29/29 markers, 14/14 CSV artifacts, and 30 concurrency trials with 1,920/1,920 exactly-once shared completions. The instrumented run verified KASAN boot and module instrumentation, UBSAN module references, active lockdep, and both targeted allocation-failure recoveries. The [post-M6-B ordinary run](https://github.com/nhatminh06/linux-virtual-accelerator/actions/runs/47994373892) passed at the documentation merge SHA.

In the ordinary QEMU campaign, median asynchronous p50/throughput were **67.839 µs / 12,712 commands/s** at depth 1, **615.073 µs / 26,265 commands/s** at depth 32, and **1,233.970 µs / 25,936 commands/s** at depth 64. These measure a virtual software path; no physical accelerator speedup is claimed. See [raw CSVs, trial ranges, and plots](performance.md).

**Accepted limitations:** strict KCSAN runtime **FAIL** on the documented pre-module boot report; initialization rollback injection **BLOCKED**; deliberate KASAN/UBSAN detector self-tests **NOT_RUN**. The [M5 closure decision](qualification.md) preserves these outcomes and the historical overwritten-log disclosure. This is not production-ready kernel infrastructure or a universal race-freedom claim.

## Build and reproduce

Never load this experimental module on the host. `make host-test` runs self-contained host regressions. For a fresh QEMU campaign, provide a configured kernel build tree and its matching bootable image, static guest compiler, and static i386 compiler, then run the [runtime-validation command](runtime-validation.md#commands-and-resources) with a new output directory. The [four-minute walkthrough](demo.md) uses preserved hosted evidence without pretending the automated guest provides an interactive shell.

## Proposed release assets and licenses

| Asset | Prepared SHA256 | Contents |
|---|---|---|
| `linux-6.12.92-corresponding-source.tar` | `ef5d59096ea6d00f435ac0ab48895e33a1c6b1ce61e020884d4cce53e6260be5` | Complete upstream Linux source, exact Kernel A config, matching symvers, license notice, build recipe, checksums. |
| `vaccel-v1.0.0-evidence.tar` | `2bfdc6fa94da48331072cdb28e18e8c7657e4d10fb284d986534df310bb336af` | Three hosted ZIPs, raw serial/CSV/fault evidence, qualification manifest, and historical failure records. |

Both assets are prepared in the primary workspace at `release-prep/v1.0.0/` and are **not published**. If the committed Kernel A binary is included in the release, publish the corresponding-source asset at the same download location and verify uploaded checksums. The repository's MIT license covers project-owned material except the dual-licensed driver source; the upstream Linux binary/source follows [GPLv2 kernel terms](kernel-source.md). Do not treat an upstream URL alone as the source distribution arrangement.
