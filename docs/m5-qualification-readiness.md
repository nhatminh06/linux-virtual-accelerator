# M5 qualification and release readiness

**Current decision: `M5_CLOSED_WITH_OWNER_ACCEPTED_LIMITATIONS`**, at qualified
main commit `45623d9e33c0f74e564d1655c1691f686061ebfb`. Both final hosted
campaigns passed. Use the [current qualification matrix](qualification.md) for
present status. The rest of this page preserves the pre-closure snapshot and
owner approval as historical records; failed, blocked, and unrun gates are not
reclassified.

## Historical pre-closure snapshot

**At this snapshot:** owner approval permitted proceeding toward M6/M7, but
final release was not authorized and hosted M5.6 qualification was pending.
Strict KCSAN remained failed; no acceptance criterion changed.

| Gate | Status | Evidence / limit |
|---|---|---|
| `M5_0` ordinary candidate validation | PASS | PR #5 final head ordinary hosted build/runtime checks passed. These do not qualify sanitizer behavior. |
| `M5_3` stream-read lifetime race | PASS | `stream_open()` correction is in the merged driver; original KCSAN finding remains documented. |
| `M5_4` Kernel A KASAN/lockdep/UBSAN instrumented workload | PASS | Fresh 6.12.92 QEMU run: 29/29 results, 14/14 validated CSVs, 30 trials, 1,920/1,920 shared completions, no duplicates/missing/unexpected work, queue recovery and module lifecycle checks passed, no kernel diagnostics. |
| `M4_3` client allocation failure | PASS | One failslab injection attributed to `vaccel_open`; `ENOMEM`, recovery, and lifecycle validated. |
| `M4_3` command allocation failure | PASS | One failslab injection attributed to `vaccel_submit`; `ENOMEM`, bounded queue accounting, recovery, and lifecycle validated. |
| `M4_3` initialization rollback injection | BLOCKED | The supported kernel lacks a narrow allowlisted failure target for worker creation/device registration; broad injection remains unsuitable. |
| `M5_5` strict KCSAN runtime | FAIL | Keep `M5_5_RUNTIME_FAIL`: the previous workload failed on the PS/2 report; after headless config, the valid self-test boot still reported `capable_wrt_inode_uidgid / kthread_data`. No post-change 100-trial campaign was run. |
| `M5_5` KCSAN self-test function | PASS | 3/3 self-tests passed. This does not override the strict boot diagnostic or turn the runtime gate into PASS. |
| `M5_6` instrumented workflow implementation | PASS | Separate manual and weekly workflow, pinned Linux source/config hashes, bounded kernel/QEMU runs, strict runtime/fault validators, failure artifact upload. It is not triggered by ordinary PR events. |
| `M5_6` hosted instrumented qualification | NOT_RUN | The workflow is in an unmerged PR. Manual dispatch and schedule are available only after the workflow is present on the default branch; this task does not merge it. Local Kernel A qualification passed. |
| `M5_6` ordinary hosted CI for PR #6 | PASS | Exact PR head passed both hosted `build` and `runtime` jobs. This is ordinary validation, not the separate instrumented workflow. |
| Deliberate KASAN/UBSAN self-tests | NOT_RUN | KASAN boot instrumentation and UBSAN module instrumentation were verified during workload runs; no separate deliberate sanitizer self-test was executed. |
| Complete sanitizer qualification / universal race freedom | NOT_RUN | The work does not establish either claim. KCSAN remains failed. |
| Release acceptance exception | APPROVED, SCOPED | Owner approval is recorded separately below; the strict KCSAN result remains FAIL. |
| M5 closure decision | PENDING | Await hosted M5.6 Kernel A qualification before recording `M5_CLOSED_WITH_OWNER_ACCEPTED_LIMITATIONS`. |
| M6/M7 | AUTHORIZED AFTER M5 CLOSURE; NOT_STARTED | Owner permits proceeding toward these phases after M5 closure. No M6 implementation is started in this task. |

## M5.4 Kernel A runtime details

The run used the archived Kernel A image and matching build tree. The image, `.config`, and `Module.symvers` hashes match their preserved copies. The current driver module was rebuilt from candidate `3b5dc3a79e9415b30167e3b568948f6f71604334`; vermagic is `6.12.92 SMP preempt mod_unload`.

The boot log reported KASAN initialized, instrumented mode, mounted debugfs, active lockdep, and `debug_locks=1` before and after the workload. `CONFIG_UBSAN=y` and UBSAN references in the rebuilt module confirm compiler instrumentation; no UBSAN or other kernel diagnostic appeared. This is a clean instrumented workload result, not a deliberate UBSAN test.

The accepted/completed shared-request count was 1,920/1,920 across 30 trials, with 0 rejected, duplicate, missing, or unexpected completions. All 29 result markers and 14 CSV artifacts passed the strict validators. The workload exercised saturation/recovery, copy-fault retry, independent clients, and repeated module load/unload.

The two failslab scenarios each ran in a disposable QEMU guest. Their first validators exposed that the fault parser rejected the guest's emitted `VACCEL_PROFILE` marker. The parser was corrected with a regression test; the preserved raw Kernel A logs then both passed strict validation without rerunning the guests. Separate ordinary-profile attempts and their rejected logs are also retained in the evidence bundle.

## M5.5 strict KCSAN record

`M5_5_RUNTIME_FAIL` remains unchanged. The `ksys_read` report led to the already-merged `stream_open()` correction. The historical hrtimer report led to the pinned upstream backport. The next boot report led to disabling PS/2 devices for the headless guest, without patching PS/2 code or relaxing KCSAN. The subsequent valid self-test boot reported a race between `capable_wrt_inode_uidgid` and `kthread_data` before `vaccel` loaded. The report remains unresolved and unfiltered. No further unrelated-kernel investigation or Kernel B campaign was performed.

The first invalid self-test attempt used an initramfs without its self-test executable. Its raw log was overwritten by the next attempt. This loss is disclosed in PR #5 and is not represented as preserved raw evidence.

## Owner approval record — separate from test outcomes

**Decision: APPROVED, 2026-12-07 (explicit owner instruction).** The owner approved the narrowly scoped release acceptance exception for the documented Linux 6.12.92 headless-guest boot-time KCSAN finding between `capable_wrt_inode_uidgid` and `kthread_data`. The report occurs before `vaccel` loads.

The approval permits proceeding toward M6 and M7 after M5 closure. It does not change `M5_5_RUNTIME_FAIL`, authorize suppressing diagnostics, claim universal race freedom, or authorize final release publication. The exception applies only to the documented report and configuration. Any new report involving the accelerator or change in runtime behavior requires a fresh owner decision.

This owner decision is an acceptance record, not a test result. Historical strict failures, the blocked initialization rollback test, the `NOT_RUN` deliberate KASAN/UBSAN self-tests, and the overwritten initial self-test log disclosure remain unchanged. At the time of this approval, M5 closure still awaited hosted M5.6 qualification; the later verified closure is in [qualification](qualification.md).

## M5.6 workflow inputs and scope

`.github/workflows/m5-instrumented.yml` runs only by manual dispatch or weekly schedule. It pins the official Linux 6.12.92 source archive, Kernel A `.config`, prebuilt `bzImage`, and `Module.symvers` by SHA-256; prepares matching headers and builds only the current external module and guest; then runs the strict 30-trial workload plus both allocation-failure scenarios. It uploads the kernel identity/config, serial logs, validators, CSVs, and failure diagnostics. The ordinary per-PR workflow remains independent.

The kernel source, original config, image, and `Module.symvers` are hash-pinned. The resolved `.config` is copied to a visible artifact name because Actions upload-artifact excludes dotfiles by default. The workflow records the archived and hosted compilers; hosted GCC must meet Linux 6.12's documented GCC 5.1 minimum, and exact module load/runtime remains the compatibility check. Package sources and runner image are not a bit-for-bit pinned toolchain. The default-branch dispatch subsequently completed in [run 47892997488](https://github.com/nhatminh06/linux-virtual-accelerator/actions/runs/47892997488).
