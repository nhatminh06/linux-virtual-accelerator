#!/usr/bin/env bash
set -euo pipefail

root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
kdir="${KDIR:-}"
output="${GUEST_BUILD_DIR:-${root}/build/guest}"
guest_cc="${GUEST_CC:-cc}"
compat_cc="${COMPAT_CC:-}"
profile="${VACCEL_PROFILE:-ordinary}"
trials="${VACCEL_CONCURRENCY_TRIALS:-30}"
case "${profile}" in ordinary|kernel-a|kernel-b) ;; *) echo "Invalid VACCEL_PROFILE" >&2; exit 2 ;; esac
if [[ ! "${trials}" =~ ^[0-9]+$ ]] || (( trials < 30 )); then
	echo "Invalid VACCEL_CONCURRENCY_TRIALS" >&2
	exit 2
fi
if [[ "${profile}" == kernel-b ]] && (( trials < 100 )); then echo "Kernel B requires at least 100 trials" >&2; exit 2; fi
mkdir -p "${output}"
output="$(cd "${output}" && pwd)"
staging="$(mktemp -d "${output}/root.XXXXXX")"
trap 'rm -rf -- "${staging}"' EXIT

kernel="${KERNEL_IMAGE:-${kdir%/build}/vmlinuz}"
if [[ -z "${kdir}" || ! -f "${kdir}/Makefile" ]]; then
	echo "Set KDIR to the configured guest kernel build tree." >&2
	exit 2
fi
if [[ ! -f "${kernel}" ]]; then
	echo "Set KERNEL_IMAGE to the bootable image matching KDIR." >&2
	exit 2
fi
if [[ -z "${compat_cc}" ]]; then
	echo "Set COMPAT_CC to a static i386 compiler (MUSL_ARCH=i386 scripts/build-musl.sh)." >&2
	exit 2
fi

make -C "${root}/driver" KDIR="${kdir}"
make -C "${root}/userspace" clean all guest-init CC="${guest_cc}" LDFLAGS=-static
make -C "${root}/tests" clean all CC="${guest_cc}" LDFLAGS=-static CONCURRENCY_TRIALS="${trials}"
make -C "${root}/tests" compat32 CC32="${compat_cc}"
if [[ "${VACCEL_FAULT_SCENARIO:-}" != "" ]]; then
	case "${VACCEL_FAULT_SCENARIO}" in client|command) ;; *) echo "Invalid VACCEL_FAULT_SCENARIO" >&2; exit 2 ;; esac
	make -C "${root}/tests" fault-injection CC="${guest_cc}" LDFLAGS=-static
fi
mkdir -p "${staging}"/{dev,proc,sys,tmp,root,vaccel}
if [[ "${VACCEL_FAULT_SCENARIO:-}" != "" ]]; then touch "${staging}/vaccel/fault-${VACCEL_FAULT_SCENARIO}"; fi
cp "${root}/driver/vaccel.ko" "${root}/userspace/vaccel_client" \
	"${root}/userspace/vaccel_bench" "${root}"/tests/test_basic \
	"${root}"/tests/test_async "${root}"/tests/test_concurrent \
	"${root}"/tests/test_invalid "${root}"/tests/test_copy_fault \
	"${root}"/tests/test_saturation "${root}"/tests/test_compat32 \
	"${root}/scripts/test-guest.sh" \
	"${staging}/vaccel/"
if [[ "${VACCEL_FAULT_SCENARIO:-}" != "" ]]; then
	cp "${root}/tests/test_fault_injection" "${staging}/vaccel/"
fi
cp "${root}/userspace/guest-init" "${staging}/init"
if [[ "${VACCEL_INSTRUMENTED:-0}" == 1 ]]; then touch "${staging}/vaccel/instrumented"; fi
printf '%s\n' "${profile}" >"${staging}/vaccel/profile"
(cd "${staging}" && find . -print0 | cpio --null -o --format=newc 2>/dev/null) | gzip -9 >"${output}/initramfs.cpio.gz"
cp "${kernel}" "${output}/bzImage"
printf 'Guest artifacts: %s\n' "${output}"
