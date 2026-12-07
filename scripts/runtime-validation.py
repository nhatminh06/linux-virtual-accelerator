#!/usr/bin/env python3
"""Build and qualify one real QEMU run, keeping diagnostics even on failure."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import platform
import re
import resource
import signal
import subprocess
import sys
import time

from guest_log import validate_log

ROOT = Path(__file__).resolve().parents[1]


def stop_process(process):
    os.killpg(process.pid, signal.SIGTERM)
    try:
        process.wait(timeout=5)
    except subprocess.TimeoutExpired:
        os.killpg(process.pid, signal.SIGKILL)
        process.wait()


def run_guest(command, log, boot_timeout, execution_timeout, env=None):
    start = time.monotonic()
    booted = None
    phase = 'exited'
    with log.open('wb') as output:
        process = subprocess.Popen(command, stdout=output, stderr=subprocess.STDOUT,
                                   start_new_session=True, env=env)
        try:
            while process.poll() is None:
                now = time.monotonic()
                if booted is None and 'VACCEL_GUEST_UNAME ' in log.read_text(errors='replace'):
                    booted = now
                if now - (booted or start) > (execution_timeout if booted else boot_timeout):
                    phase = 'execution-timeout' if booted else 'boot-timeout'
                    stop_process(process)
                    break
                time.sleep(0.05)
        except BaseException:
            stop_process(process)
            raise
    return (124 if phase.endswith('timeout') else process.returncode), phase, time.monotonic() - start


def qualify_log(path, release, profile='ordinary', trials=30):
    _, summary = validate_log(path, profile, trials)
    if summary['synthetic']:
        raise ValueError('synthetic input cannot qualify runtime')
    if summary['guest_kernel_release'] != release or summary['guest_architecture'] != 'x86_64':
        raise ValueError('guest release/architecture does not match the module build tree')
    return summary


def capture(command):
    return subprocess.check_output(command, cwd=ROOT, text=True, stderr=subprocess.STDOUT).strip()


def kcsan_instrumented(module):
    symbols = capture(['nm', '-u', str(module)]).splitlines()
    return ('__kcsan_check_access' in '\n'.join(symbols) and
            any(re.search(r'__tsan_(?:read|write)', symbol) for symbol in symbols))


def identity(path):
    path = Path(path).resolve()
    return {'path': str(path), 'sha256': hashlib.sha256(path.read_bytes()).hexdigest()}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True, help='new evidence directory')
    parser.add_argument('--origin', choices=('local', 'hosted'), default='local')
    parser.add_argument('--profile', choices=('ordinary', 'kernel-a', 'kernel-b'), required=True)
    parser.add_argument('--concurrency-trials', type=int, default=30)
    parser.add_argument('--build-timeout', type=int, default=300)
    parser.add_argument('--boot-timeout', type=int, default=120)
    parser.add_argument('--execution-timeout', type=int)
    args = parser.parse_args()
    if args.execution_timeout is None:
        args.execution_timeout = 600 if args.profile == 'kernel-b' else 180
    if min(args.build_timeout, args.boot_timeout, args.execution_timeout, args.concurrency_trials) <= 0:
        parser.error('timeouts must be positive seconds')
    if args.profile == 'kernel-b' and args.concurrency_trials < 100:
        parser.error('Kernel B requires at least 100 concurrency trials')
    args.output = args.output.resolve()
    args.output.mkdir(parents=True, exist_ok=False)
    start = time.monotonic()
    evidence = {'origin': args.origin, 'profile': args.profile, 'concurrency_trials': args.concurrency_trials, 'gate': 'FAIL', 'commands': [],
                'host': {'uname': platform.uname()._asdict(),
                         'os_release': platform.freedesktop_os_release()},
                'timeouts_seconds': {'build': args.build_timeout, 'boot': args.boot_timeout,
                                     'execution': args.execution_timeout},
                'limits': ['QEMU TCG validates software control paths, not hardware performance.',
                           'No sanitizer campaign; hosted qualification requires exact candidate SHA.']}
    env = os.environ.copy()

    def command(argv, name, timeout):
        record = {'argv': list(map(str, argv)), 'log': name}
        evidence['commands'].append(record)
        before = time.monotonic()
        with (args.output / name).open('wb') as output:
            process = subprocess.Popen(record['argv'], cwd=ROOT, env=env, stdout=output,
                                       stderr=subprocess.STDOUT, start_new_session=True)
            try:
                record['exit_status'] = process.wait(timeout=timeout)
            except subprocess.TimeoutExpired:
                stop_process(process)
                record['exit_status'] = 124
        record['duration_seconds'] = time.monotonic() - before
        if record['exit_status']:
            raise ValueError(f'{name} failed with status {record["exit_status"]}')

    try:
        evidence['git_commit'] = capture(['git', 'rev-parse', 'HEAD'])
        evidence['git_status'] = capture(['git', 'status', '--porcelain', '--untracked-files=normal'])
        if args.origin == 'hosted':
            if env.get('GITHUB_ACTIONS') != 'true' or env.get('EXPECTED_COMMIT', env.get('GITHUB_SHA')) != evidence['git_commit']:
                raise ValueError('hosted evidence must run on the exact GITHUB_SHA')
            evidence['github_event_sha'] = env.get('GITHUB_SHA')
            evidence['hosted_run_url'] = (f'{env["GITHUB_SERVER_URL"]}/{env["GITHUB_REPOSITORY"]}'
                                          f'/actions/runs/{env["GITHUB_RUN_ID"]}')
        kdir = Path(env['KDIR']).resolve()
        kernel = Path(env['KERNEL_IMAGE']).resolve()
        release = (kdir / 'include/config/kernel.release').read_text().strip()
        kernel_config = (kdir / '.config').read_text()
        if args.profile == 'kernel-b' and (
                'CONFIG_KCSAN=y' not in kernel_config or
                'CONFIG_KCSAN_STRICT=y' not in kernel_config or
                'CONFIG_KCSAN_SELFTEST=y' not in kernel_config or
                'CONFIG_KASAN=y' in kernel_config):
            raise ValueError('Kernel B requires strict KCSAN with KASAN disabled')
        evidence['kernel'] = {'release': release, 'image': identity(kernel), 'build_tree': str(kdir),
                              'config': identity(kdir / '.config'),
                              'module_symvers': identity(kdir / 'Module.symvers')}
        facilities = {name: f'CONFIG_{name}=y' in kernel_config for name in
                      ('FAULT_INJECTION', 'FAILSLAB', 'FAIL_PAGE_ALLOC',
                       'FUNCTION_ERROR_INJECTION')}
        evidence['fault_injection'] = {
            'gate': 'M4_3_BLOCKED' if not facilities['FAULT_INJECTION'] else 'M4_3_NOT_RUN',
            'performed': False,
            'facilities': facilities,
            'targets': ['open:kzalloc(client)', 'submit:kmalloc(command)',
                        'completion:embedded ring (no allocation)', 'init:kthread_run'],
            'triggered': [], 'observed_errors': [], 'recovery_verified': False}
        evidence['toolchain'] = {
            'native': capture([env.get('GUEST_CC', 'cc'), '--version']),
            'compat': capture([env['COMPAT_CC'], '--version']),
            'module': capture(['clang' if 'LLVM=1' in env.get('KBUILD_FLAGS', '') or
                              'CONFIG_CC_IS_CLANG=y' in (kdir / '.config').read_text() else 'gcc', '--version']),
            'qemu': capture(['qemu-system-x86_64', '--version'])}
        evidence['cpu_count'] = os.cpu_count()
        evidence['memory'] = Path('/proc/meminfo').read_text()
        env['GUEST_BUILD_DIR'] = str(args.output / 'guest')
        env['VACCEL_PROFILE'] = args.profile
        env['VACCEL_CONCURRENCY_TRIALS'] = str(args.concurrency_trials)
        env.setdefault('QEMU_MEMORY', '2G')
        env.setdefault('QEMU_SMP', '4' if args.profile == 'kernel-b' else '2')
        env.setdefault('QEMU_CPU', 'Haswell')
        if args.profile == 'kernel-b' and int(env['QEMU_SMP']) < 2:
            raise ValueError('Kernel B requires at least two QEMU vCPUs')
        evidence['guest_environment'] = {key: env[key] for key in
            ('KDIR', 'KERNEL_IMAGE', 'GUEST_CC', 'COMPAT_CC', 'GUEST_BUILD_DIR',
             'QEMU_MEMORY', 'QEMU_SMP', 'QEMU_CPU', 'VACCEL_PROFILE',
             'VACCEL_CONCURRENCY_TRIALS') if key in env}
        evidence['guest_environment']['QEMU_APPEND'] = env.get('QEMU_APPEND', '')
        command(['make', 'host-test'], 'host-tests.log', args.build_timeout)
        command(['bash', str(ROOT / 'scripts/build-guest.sh')], 'build.log', args.build_timeout)
        evidence['module'] = identity(ROOT / 'driver/vaccel.ko')
        evidence['module']['vermagic'] = capture(['modinfo', '-F', 'vermagic', str(ROOT / 'driver/vaccel.ko')])
        if evidence['module']['vermagic'].split()[0] != release:
            raise ValueError('module vermagic does not match build tree release')
        if args.profile == 'kernel-b':
            if not kcsan_instrumented(ROOT / 'driver/vaccel.ko'):
                raise ValueError('external module lacks KCSAN compiler instrumentation')
            evidence['module']['kcsan_instrumented'] = True
        env['INITRAMFS_IMAGE'] = str(args.output / 'guest/initramfs.cpio.gz')
        env['KERNEL_IMAGE'] = str(args.output / 'guest/bzImage')
        evidence['guest_environment'].update({key: env[key] for key in ('INITRAMFS_IMAGE', 'KERNEL_IMAGE')})
        evidence['initramfs'] = identity(env['INITRAMFS_IMAGE'])
        evidence['booted_image'] = identity(env['KERNEL_IMAGE'])
        if evidence['booted_image']['sha256'] != evidence['kernel']['image']['sha256']:
            raise ValueError('packaged kernel image differs from recorded source image')
        argv = ['bash', '-x', str(ROOT / 'scripts/run-qemu.sh')]
        record = {'argv': argv, 'log': 'serial.log'}
        evidence['commands'].append(record)
        status, phase, duration = run_guest(argv, args.output / 'serial.log',
                                             args.boot_timeout, args.execution_timeout, env=env)
        record.update(exit_status=status, phase=phase, duration_seconds=duration)
        if status:
            raise ValueError(f'QEMU failed: {phase}, status {status}')
        command(['bash', str(ROOT / 'scripts/validate-guest-log.sh'), str(args.output / 'serial.log'),
                 args.profile, str(args.concurrency_trials)],
                'validation.log', 30)
        evidence['results'] = qualify_log(args.output / 'serial.log', release, args.profile, args.concurrency_trials)
        evidence['serial_log'] = identity(args.output / 'serial.log')
        command([sys.executable, str(ROOT / 'scripts/extract-guest-results.py'),
                 str(args.output / 'serial.log'), str(args.output / 'artifacts'),
                 args.profile, str(args.concurrency_trials)], 'extraction.log', 30)
        artifacts = sorted((args.output / 'artifacts').glob('*.csv'))
        if len(artifacts) != 14:
            raise ValueError(f'expected 14 extracted artifacts, found {len(artifacts)}')
        evidence['artifacts'] = {path.name: identity(path) for path in artifacts}
        if evidence['git_status']:
            raise ValueError('dirty worktree: runtime ran, but cannot qualify an exact candidate commit')
        if args.profile == 'kernel-b':
            evidence['gate'] = 'M5_5_LOCAL_PASS'
        else:
            evidence['gate'] = 'M4_4_HOSTED_PASS' if args.origin == 'hosted' else 'M4_4_LOCAL_PASS'
    except (OSError, ValueError, KeyError, subprocess.SubprocessError) as error:
        evidence['error'] = str(error)
    finally:
        evidence['duration_seconds'] = time.monotonic() - start
        usage = resource.getrusage(resource.RUSAGE_CHILDREN)
        evidence['resources'] = {'children_max_rss_kib': usage.ru_maxrss,
                                 'children_user_seconds': usage.ru_utime,
                                 'children_system_seconds': usage.ru_stime}
        (args.output / 'evidence.json').write_text(json.dumps(evidence, indent=2) + '\n')
        summary = [f'# {evidence["gate"]}', '', f'Origin: {args.origin}',
                   f'Commit: {evidence.get("git_commit", "unavailable")}',
                   f'Duration: {evidence["duration_seconds"]:.2f} seconds',
                   f'Results: {json.dumps(evidence.get("results", {}))}',
                   f'Error: {evidence.get("error", "none")}', '',
                   'See evidence.json and command logs for identities, exit statuses, resources, and limitations.']
        (args.output / 'summary.md').write_text('\n'.join(summary) + '\n')
        print('\n'.join(summary))
    return 0 if evidence['gate'].endswith('_PASS') else 1


if __name__ == '__main__':
    sys.exit(main())
