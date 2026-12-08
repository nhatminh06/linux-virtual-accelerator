# Kernel A source and redistribution package

The repository includes `.github/kernels/kernel-a-6.12.92.bzImage` (33,256,448 bytes, SHA256 `ba1f9eb99738d706ff4f462113643c73587cb4c02151cf048ee40871bbd1dda4`) and matching `Module.symvers` (SHA256 `178f1db5727a6bcc9df4fc945b2d857d3d6efecde2855d87d1452bb84af66229`). They keep instrumented hosted CI working without a fresh kernel build each run.

**Exact source:** the official [Linux 6.12.92 archive](https://cdn.kernel.org/pub/linux/kernel/v6.x/linux-6.12.92.tar.xz), SHA256 `0fe376b7db3cac4456b38291bee4faa7091cb8befaa6f9870314f5d1282f9e3e`. Comparing every original local source member with `tar -dJf` reported filesystem mode/owner differences but no content, size, or missing-file differences. Kernel A has **no source patch**. The separate Kernel B KCSAN experiment used an hrtimer backport and did not produce this binary.

The [committed Kernel A config](evidence/m5.6-final/kernel-a.config) has SHA256 `99ed32b08b3d09403b6b124c18a5ce2b50f9fbcde4bc5f5929ddd53c90f934cb`. The source archive includes Kbuild scripts, `COPYING`, and `LICENSES/`. The archived config names GCC 16.2.1 20260810 as the kernel compiler; hosted CI uses GCC 13.3.0 for the external module. The original shell command and complete binary toolchain set were not preserved. This is a reproduction recipe, not a bit-identical build claim:

```sh
mkdir -p kernel-src kernel-out
tar -xJf linux-6.12.92.tar.xz --strip-components=1 -C kernel-src
cp docs/evidence/m5.6-final/kernel-a.config kernel-out/.config
make -C kernel-src O="$PWD/kernel-out" ARCH=x86_64 olddefconfig
make -C kernel-src O="$PWD/kernel-out" ARCH=x86_64 -j2 bzImage modules
sha256sum kernel-out/arch/x86/boot/bzImage kernel-out/Module.symvers
```

**License:** the upstream [kernel licensing rules](https://docs.kernel.org/process/license-rules.html) identify GPL version 2 only and the Linux syscall exception. [GPLv2 section 3](https://www.gnu.org/licenses/old-licenses/gpl-2.0.html#SEC3) governs binary distribution with corresponding source. The project MIT license does not cover the kernel image. The driver source is separately marked `MIT OR GPL-2.0-only`.

A prepared, unpublished corresponding-source asset is at `release-prep/v1.0.0/linux-6.12.92-corresponding-source.tar` in the primary workspace (SHA256 `ef5d59096ea6d00f435ac0ab48895e33a1c6b1ce61e020884d4cce53e6260be5`). It contains the complete upstream source tarball, exact config, matching `Module.symvers`, `COPYING`, build instructions, third-party notice, and checksums. Publish it alongside any v1.0.0 kernel binary asset at the same release download location and verify uploaded hashes. An upstream URL alone is not the distribution arrangement.
