# Four-minute demonstration

This walkthrough uses the verified hosted evidence and the frozen source. The
automated QEMU guest runs PID 1 tests and powers off; it has **no interactive
shell**. No demonstration video has been recorded. A live rerun is optional
and requires a matching boot image/build tree and static guest compilers; never
load the experimental module on the host.

From the repository root, obtain the unpublished evidence bundle during M7
review. Set `ASSET_DIR` to the absolute directory holding the prepared assets
(currently the primary workspace's `release-prep/v1.0.0/`), then run:

```sh
(cd "$ASSET_DIR" && sha256sum -c SHA256SUMS)
tar -xf "$ASSET_DIR/vaccel-v1.0.0-evidence.tar" -C /tmp
(cd /tmp/evidence && sha256sum -c SHA256SUMS)
mkdir -p /tmp/vaccel-demo-ordinary /tmp/vaccel-demo-instrumented
unzip -q /tmp/evidence/ordinary-16090548637.zip -d /tmp/vaccel-demo-ordinary
unzip -q /tmp/evidence/instrumented-16091734151.zip -d /tmp/vaccel-demo-instrumented
./scripts/validate-guest-log.sh /tmp/vaccel-demo-ordinary/run/serial.log ordinary 30
./scripts/validate-guest-log.sh /tmp/vaccel-demo-instrumented/build/m5.6/kernel-a-clean/serial.log kernel-a 30
python3 scripts/validate-fault-log.py client /tmp/vaccel-demo-instrumented/build/m5.6/fault-client/serial.log
python3 scripts/validate-fault-log.py command /tmp/vaccel-demo-instrumented/build/m5.6/fault-command/serial.log
```

Use fresh `/tmp` destinations if these paths already exist. The archive
commands show **recorded evidence**; running the validators again is live
analysis of those files, not a new guest run.

| Time | Show and say | Command |
|---|---|---|
| 0:00–0:35 | “This software-only character driver models an accelerator control path. Each open file description owns a completion ring; accepted requests enter one 64-entry FIFO.” Show the [architecture](architecture.md). | `rg -n 'struct vaccel_client|command_queue|VACCEL_QUEUE_CAPACITY' driver/vaccel.c include/vaccel_uapi.h` |
| 0:35–1:15 | “Synchronous add returns through one ioctl. Asynchronous submit reserves a completion slot, the worker computes, then poll and read deliver the matching ID.” Point out copy checks and overflow handling. | `rg -n 'vaccel_sync_add|vaccel_submit|vaccel_worker|vaccel_read|vaccel_poll' driver/vaccel.c` and `rg -n 'run_sync|run_async|poll\(' userspace/vaccel_client.c` |
| 1:15–2:00 | “The automated guest ran seven tests, including compat32, isolation, saturation/recovery, and 30 shared-descriptor trials.” Show the result markers and accounting; the guest then powers off. | `rg 'VACCEL_RESULT (test_|load_unload_20)|test_concurrent: PASS trials=|VACCEL_FINAL|reboot: Power down' /tmp/vaccel-demo-ordinary/run/serial.log` |
| 2:00–2:35 | “A disposable instrumented guest injected exactly one allocation failure into client open and command submit, then verified recovery.” Show target names and final markers. | `rg 'VACCEL_FAULT |VACCEL_FAULT_FINAL|vaccel_open\+|vaccel_submit\+' /tmp/vaccel-demo-instrumented/build/m5.6/fault-{client,command}/serial.log` |
| 2:35–3:20 | “The ordinary QEMU benchmark shows throughput rising to depth 32 while async latency rises with queueing. The two clients have separate measurement windows.” Show the [plots and table](performance.md). | `python3 benchmarks/analysis.py docs/evidence/m6-b-ordinary-csv/depth32-trial2.csv` |
| 3:20–4:00 | “The qualification is bounded: strict KCSAN remains FAIL, initialization rollback is BLOCKED, and deliberate sanitizer detector tests are NOT_RUN.” Show the [current matrix](qualification.md). | `rg 'KCSAN|rollback|detector self-tests' docs/qualification.md` |

`analysis.py` writes a trial SVG beside its input CSV; running the final command
in a clean checkout creates a local untracked plot. The verified values for
depth 32 are median async p50 **615.073 µs** and median throughput **26,265
commands/s**. These measure QEMU TCG software behavior, not a physical GPU.

For an actual new guest campaign, install a matching kernel image/build tree,
set `KDIR`, `KERNEL_IMAGE`, `GUEST_CC`, and `COMPAT_CC`, then run the documented
[`runtime-validation.py` command](runtime-validation.md#commands-and-resources)
with `--profile ordinary --concurrency-trials 30 --output` pointing to a new
directory. That run takes longer than this four-minute evidence walkthrough.
