# Current qualification — M6-B

**Decision: `M5_CLOSED_WITH_OWNER_ACCEPTED_LIMITATIONS`.** The qualified executable tree is commit [`45623d9e33c0f74e564d1655c1691f686061ebfb`](https://github.com/nhatminh06/linux-virtual-accelerator/commit/45623d9e33c0f74e564d1655c1691f686061ebfb), tree `b4d1146418290e840ab6e27f499c256f6ea18a7c`. This documentation milestone does not change that executable tree. Closure uses the [owner's scoped acceptance decision](m5-qualification-readiness.md#owner-approval-record--separate-from-test-outcomes); it does not turn a failed test into a pass or authorize release publication.

| Gate | Status | Current evidence and boundary |
|---|---|---|
| Ordinary hosted runtime | **PASS** | [Run 47890716629](https://github.com/nhatminh06/linux-virtual-accelerator/actions/runs/47890716629), exact main SHA, Linux 6.8.0-155-generic; 29/29 markers, 14/14 CSVs, clean shutdown. |
| Kernel A hosted runtime | **PASS** | [Run 47892997488](https://github.com/nhatminh06/linux-virtual-accelerator/actions/runs/47892997488), exact main SHA, Linux 6.12.92; 29/29 markers, 14/14 CSVs, clean shutdown. |
| Shared-descriptor concurrency, each campaign | **PASS** | 30 trials; 1,920 accepted and 1,920 completed shared requests; zero rejected, duplicate, missing, or unexpected completions. Independent-client, recovery, duplicate-descriptor, copy-fault retry, saturation, and module lifecycle checks passed. |
| Kernel A KASAN, UBSAN, lockdep | **PASS, workload scope** | KASAN boot initialization, `__asan_` and `__ubsan_handle_` module references, active lockdep and `debug_locks=1` before and after workload; no reported kernel diagnostics. |
| Client allocation failure | **PASS** | Failslab failure attributed to `vaccel_open`; expected `ENOMEM`, recovery and lifecycle passed. |
| Command allocation failure | **PASS** | Failslab failure attributed to `vaccel_submit`; expected `ENOMEM`, bounded accounting, recovery and lifecycle passed. |
| Instrumented workflow aggregate | **PASS** | Pinned Kbuild preparation, workload, sanitizer symbol check, and both fault scenarios succeeded in run 47892997488. |
| Strict KCSAN runtime | **FAIL** | Historical `M5_5_RUNTIME_FAIL` remains; the headless 6.12.92 self-test boot reported `capable_wrt_inode_uidgid / kthread_data` before `vaccel` loaded. No clean 100-trial KCSAN campaign followed. |
| Initialization rollback fault injection | **BLOCKED** | No narrow allowlisted kernel failure target for worker creation/device registration; broad injection is unsuitable. |
| Deliberate KASAN/UBSAN detector self-tests | **NOT_RUN** | Instrumented workload and module-symbol checks do not prove detector self-test coverage. |
| Universal race freedom / complete sanitizer qualification | **NOT_RUN** | Neither claim follows from these bounded campaigns. |

The ordinary kernel lacks the instrumentation needed for sanitizer or fault-injection claims. The instrumented kernel is used for correctness evidence, **not** the performance comparison in [performance.md](performance.md). Historical failures, dated measurements, and the overwritten initial KCSAN self-test log disclosure remain in [M5 readiness](m5-qualification-readiness.md), [KCSAN](m5.5-kcsan.md), and [validation](validation.md).

## Independent evidence verification

Both GitHub archives were downloaded and matched the supplied ZIP SHA256 values. Their `evidence.json` files agree on the exact commit and event SHA and record clean worktrees. The current repository validators independently accepted both serial logs (29 results and 14 artifacts each), both fault logs, and clean shutdown. Independently extracted CSVs matched all 14 uploaded CSVs byte for byte per campaign; all per-file SHA256 values in `evidence.json` matched. The Kernel A image, original and resolved configs, and `Module.symvers` matched the pinned hashes; the uploaded module hash and sanitizer references were checked. See the [machine-readable manifest](evidence/m6-b-manifest.json).

| Archive | GitHub artifact | SHA256 | Local preservation |
|---|---:|---|---|
| Ordinary | 16090548637 | `f05bceadaa4370773637a71c26b3e5a9155ec3bec35ad7bbe8d85b240360ae1a` | `build/evidence/m6-b-final/ordinary-16090548637.zip` |
| Instrumented | 16091734151 | `5eacf4da26da5fa4085d164ed3fc6a08ac350379de0c6a56f78a94fa835215a5` | `build/evidence/m6-b-final/instrumented-16091734151.zip` |

The local ZIPs and `SHA256SUMS` are held under the primary project workspace's ignored `build/evidence/m6-b-final/`, outside the disposable documentation clone. They are **not** in Git or a published release asset. The 14 ordinary raw CSVs and their checksums are committed under [`docs/evidence/m6-b-ordinary-csv/`](evidence/m6-b-ordinary-csv/), so the benchmark inputs remain public after Actions artifacts expire. Preserve the local ZIPs during M7 release review; arrange durable external storage before any local cleanup.

## Reproduce the checks

With the artifact ZIPs downloaded to the paths above, verify `sha256sum -c build/evidence/m6-b-final/SHA256SUMS`, unzip each into a fresh directory, run `scripts/validate-guest-log.sh SERIAL ordinary 30` or `... SERIAL kernel-a 30`, and run `python3 scripts/validate-fault-log.py {client|command} FAULT_SERIAL` for the two Kernel A fault logs. `scripts/extract-guest-results.py SERIAL NEW_DIR PROFILE 30` re-extracts all 14 CSVs; compare them with the archive's `artifacts/` directory. The exact paths, identities, per-file hashes, environment, and reproduction command arguments are in each archive's `evidence.json` and the committed manifest.

## CI optimization observed at this closure

PR #9 kept PR validation and post-merge `main` validation, removed redundant feature-branch push runs, selected matching minimal runtime kernel packages, used `--no-install-recommends`, printed failing fault validators, and added a hash-checked Linux source archive cache with a download fallback. The pre-change PR #8 had two ordinary workflow runs for the same head; the final main commit has one ordinary push run. No coverage or action pin was removed.

| Instrumented hosted run | Package archives | Package install step | Job elapsed | Source cache |
|---|---:|---:|---:|---|
| [Before, 47884039453](https://github.com/nhatminh06/linux-virtual-accelerator/actions/runs/47884039453) | 64.4 MB | 6m 15s | 9m 38s | No cache step |
| [After, 47892997488](https://github.com/nhatminh06/linux-virtual-accelerator/actions/runs/47892997488) | 42.9 MB | 16s | 4m 15s | Miss, then saved |

The package reduction is 21.5 MB for these runs. The install-time difference includes a documented slow network transfer in the earlier run (64.4 MB took 5m 30s versus 42.9 MB in 2s), so it is **not** an isolated optimization speedup. The final cache-miss path succeeded and SHA256 verification remained active; a cache-hit runtime was not measured. The final ordinary run's build and runtime jobs took 59s and 4m 22s respectively; package archives were 40.2 MB and 110 MB, and the runtime package step took 2m 46s. The earlier ordinary PR run was cancelled during a 25-minute package step, so there is no valid before/after ordinary total-runtime comparison.

## Kernel binary and release packaging

The committed Kernel A `bzImage` is 33,256,448 bytes (SHA256 `ba1f9eb99738d706ff4f462113643c73587cb4c02151cf048ee40871bbd1dda4`); matching `Module.symvers` is 729,303 bytes. The source is the official [Linux 6.12.92 archive](https://cdn.kernel.org/pub/linux/kernel/v6.x/linux-6.12.92.tar.xz), SHA256 `0fe376b7db3cac4456b38291bee4faa7091cb8befaa6f9870314f5d1282f9e3e`. The checked-in [Kernel A config](evidence/m5.6-final/kernel-a.config), matching symvers, [build identities](evidence/m5.6-final/artifact-identities.txt), and hosted resolved config document the build; the archived compiler identifies GCC 16.2.1, while the hosted external module used GCC 13.3.0.

The [Linux kernel licensing rules](https://docs.kernel.org/process/license-rules.html) describe the kernel as GPL version 2 only, with the Linux syscall exception. Distribution of this binary calls for the corresponding source and build/config material under [GPLv2 section 3](https://www.gnu.org/licenses/old-licenses/gpl-2.0.html#SEC3); a link to an upstream tarball alone should not be assumed to settle every distribution obligation, especially if a build used changes. M7 should verify exact source/patch provenance and make a durable corresponding-source offer alongside any release asset. The project MIT license does not relicense the kernel image. The image stays in Git for working CI; no binary migration or history rewrite is proposed in M6-B.
