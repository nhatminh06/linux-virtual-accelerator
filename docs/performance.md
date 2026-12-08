# Final ordinary benchmark campaign

The final non-instrumented [main run 47890716629](https://github.com/nhatminh06/linux-virtual-accelerator/actions/runs/47890716629) measured the software control path at commit `45623d9e33c0f74e564d1655c1691f686061ebfb`. It ran Linux 6.8.0-155-generic in QEMU 8.2.2 TCG, with two Haswell vCPUs and 2 GiB guest memory on an Ubuntu 24.04.5 hosted runner (four host CPUs, about 16 GB host RAM). Guest, compat, and external-module compiler: GCC 13.3.0. The [manifest](evidence/m6-b-manifest.json) records image/config hashes, exact toolchain strings, commands, and checksums.

`vaccel_bench` discarded 100 warmups per run and recorded 1,000 synchronous and 1,000 asynchronous operations per CSV. Queue depths 1, 8, 32 and 64 each had three trials; two depth-32 clients ran concurrently in a separate workload. The [14 raw CSVs](evidence/m6-b-ordinary-csv/) and [per-trial summaries](evidence/m6-b-per-trial.csv) are committed. Numbers below are medians of three **per-trial** statistics, using the existing [`analysis.py`](../benchmarks/analysis.py) percentile method and each mode's own first-start/last-end throughput window. Ranges show trial-to-trial throughput variation, not confidence intervals.

| Depth | Sync p50 / p95 / p99 (µs) | Sync commands/s, median (range) | Async p50 / p95 / p99 (µs) | Async commands/s, median (range) |
|---:|---:|---:|---:|---:|
| 1 | 10.369 / 11.310 / 48.720 | 59,943 (57,843–63,556) | 67.839 / 104.715 / 128.160 | 12,712 (12,209–14,200) |
| 8 | 10.307 / 11.173 / 25.297 | 61,750 (59,869–62,653) | 204.110 / 325.505 / 372.253 | 20,232 (19,104–26,054) |
| 32 | 10.440 / 11.347 / 27.498 | 62,102 (61,633–64,450) | 615.073 / 711.088 / 748.354 | 26,265 (25,986–26,871) |
| 64 | 10.322 / 11.779 / 50.948 | 62,236 (57,845–62,362) | 1,233.970 / 1,349.396 / 1,393.927 | 25,936 (24,011–26,061) |

![Asynchronous p50, p95 and p99 latency by queue depth](evidence/m6-b-async-latency.svg)

![Asynchronous throughput medians and trial ranges by queue depth](evidence/m6-b-async-throughput.svg)

Higher depth raised asynchronous latency substantially while throughput rose from depth 1 to 32 and then levelled off in this campaign. Synchronous latency was roughly 10 µs at p50 across depths. The two concurrent clients reported separate async p50/p95/p99 values of **673.637/1,189.216/1,383.326 µs** and **703.466/1,240.644/1,384.061 µs**, with separate 21,516 and 19,233 commands/s windows. Their throughput values must not be added as an aggregate rate because the harness records independent start/end windows. Their different tail latencies and rates show contention and scheduling variation; one paired TCG run does not isolate a cause.

Synchronous latency is timed immediately before and after the add ioctl;
asynchronous latency is timed immediately before submit and after its matching
completion read, including queue wait. `CLOCK_MONOTONIC` timestamps and throughput include QEMU TCG, host scheduling, and guest overhead. These are **not** GPU results, physical accelerator performance, CUDA results, or evidence of speedup over another implementation. The KASAN/UBSAN/lockdep campaign is [qualification evidence](qualification.md), not a performance baseline. Earlier 2026-11 measurements remain [historical](validation.md).

## Reproduce the analysis

The raw CSVs can be analyzed without a VM or extra Python packages:

```sh
for csv in docs/evidence/m6-b-ordinary-csv/*.csv; do
  python3 benchmarks/analysis.py "$csv"
done
(cd docs/evidence/m6-b-ordinary-csv && sha256sum -c SHA256SUMS)
```

`analysis.py` prints mode, count, mean, p50/p95/p99, and commands/s for each trial and writes a latency-over-iteration SVG beside each input. The published tables and summary plots use those per-trial results. To rerun the *campaign*, follow [runtime qualification](runtime-validation.md) with a matching Linux image/build tree and `--profile ordinary --concurrency-trials 30`; use a fresh output directory and the exact main commit above for comparison. The source ZIP and SHA256 are in [qualification](qualification.md); the committed CSVs are durable public raw data.
