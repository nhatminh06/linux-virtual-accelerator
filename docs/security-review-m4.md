# M4 security review

## Scope and result

Reviewed the unchanged driver ownership and userspace-copy paths in
`driver/vaccel.c` (client lifetime at lines 124–149, admission and rollback at
167–217, and read-copy behavior at 232–273), the new native guest tests, the
runtime/build shell scripts, the Python serial validator and runner, and the
GitHub Actions workflow. The
review found no actionable security defect in the changed paths. This review is
source-level and does not prove kernel memory safety or replace dynamic analysis.

## Checks

- Driver user pointers at `driver/vaccel.c:157–164`, `175–185`, and `259–273`
  are accessed through `copy_from_user` and
  `copy_to_user`; accepted commands hold a `kref` until worker completion; ring
  capacity is reserved before enqueue. M4 specifically tests invalid pointers
  and completion retention after `EFAULT`.
- Guest build staging uses a fresh `mktemp` directory and removes only that
  staging directory on exit. Test workloads and QEMU execution remain bounded.
- CI at `.github/workflows/ci.yml:1–8` grants only `contents: read`, disables
  persisted checkout credentials,
  pins Actions by commit SHA, does not pass secrets to guest runtime, and uploads
  evidence with `if: always()`.
- ShellCheck 0.11.0 and Actionlint 1.7.12 completed without findings.

## Limits

Sparse 0.6.5-rc1 passed the kernel build's `C=1` check. Coccinelle 1.3.3 was
extracted under `/tmp` from the official Inria precompiled archive (SHA-256
`d52a93449309258ada0abb1aceef79129c255cba6f062590d0e0d50f134ba53b`); upstream
publishes no detached signature for this archive. Three upstream kernel rules
(`alloc_cast`, `kfree_mismatch`, `kfree`) reported no findings. The installed
kernel lacks generic fault-injection support. A Clang Static Analyzer attempt
could not analyze this kernel module: Kbuild integration produced no analyzer
reports, and direct analysis with the packaged kernel's compiler flags failed
on unsupported compiler options/configuration assumptions. The module itself
builds with the matching Clang 23.1.5 Kbuild toolchain. These are tool
compatibility limits, not clean analyzer results.
