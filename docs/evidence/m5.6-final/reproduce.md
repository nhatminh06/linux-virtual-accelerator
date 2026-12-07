# M5.4 Kernel A requalification reproduction

The recorded run was performed from candidate `3b5dc3a79e9415b30167e3b568948f6f71604334` using the preserved Linux 6.12.92 Kernel A image and matching Kbuild tree. Keep the KASAN/UBSAN/lockdep config and image paired; the recorded hashes are in `artifact-identities.txt`.

```sh
PROJECT=/home/pnmynh/Projects/linux-virtual-accelerator
KDIR="$PROJECT/.m5-kernel/output/x86_64"
KERNEL_IMAGE="$PROJECT/.m5-kernel/qualification/kernel-a-final/artifacts/kernel-a.bzImage"
GUEST_CC="$PROJECT/build/musl/bin/musl-gcc"
COMPAT_CC="$PROJECT/build/musl-i386/bin/musl-gcc"

KDIR="$KDIR" KERNEL_IMAGE="$KERNEL_IMAGE" GUEST_CC="$GUEST_CC" \
COMPAT_CC="$COMPAT_CC" VACCEL_INSTRUMENTED=1 \
python3 scripts/runtime-validation.py --origin local --profile kernel-a \
  --concurrency-trials 30 --build-timeout 600 --boot-timeout 180 \
  --execution-timeout 300 --output "$PROJECT/.m5-kernel/qualification/new-kernel-a-run"

for scenario in client command; do
  BUILD="$PROJECT/.m5-kernel/qualification/new-fault-$scenario"
  VACCEL_INSTRUMENTED=1 VACCEL_PROFILE=kernel-a \
    VACCEL_FAULT_SCENARIO="$scenario" VACCEL_CONCURRENCY_TRIALS=30 \
    KDIR="$KDIR" KERNEL_IMAGE="$KERNEL_IMAGE" GUEST_BUILD_DIR="$BUILD" \
    GUEST_CC="$GUEST_CC" COMPAT_CC="$COMPAT_CC" scripts/build-guest.sh
  timeout --signal=TERM --kill-after=5s 180s env \
    KERNEL_IMAGE="$BUILD/bzImage" INITRAMFS_IMAGE="$BUILD/initramfs.cpio.gz" \
    bash scripts/run-qemu.sh > "$BUILD/serial.log" 2>&1
  python3 scripts/validate-fault-log.py "$scenario" "$BUILD/serial.log"
done
```

The Kbuild/image source and config are only read; no kernel rebuild is needed for this local reproduction. Fault injection runs only inside bounded disposable QEMU guests. Never load `vaccel.ko` on the host.

To verify this evidence bundle from its directory, run `sha256sum -c SHA256SUMS`.
