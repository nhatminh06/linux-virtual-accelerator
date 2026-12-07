"""Runner control tests use a fake external QEMU, never runtime evidence."""
import importlib.util
from contextlib import redirect_stdout
import io
import json
import os
import shutil
import subprocess
import sys
from unittest.mock import patch
from pathlib import Path
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]


class RuntimeControl(unittest.TestCase):
    def setUp(self):
        import sys
        sys.path.insert(0, str(ROOT / 'scripts'))
        spec = importlib.util.spec_from_file_location('runtime_validation', ROOT / 'scripts/runtime-validation.py')
        self.module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(self.module)
        self.directory = tempfile.TemporaryDirectory()
        self.addCleanup(self.directory.cleanup)
        self.log = Path(self.directory.name) / 'serial.log'

    def test_boot_timeout(self):
        status, phase, _ = self.module.run_guest(['sh', '-c', 'sleep 20'], self.log, 0.1, 2)
        self.assertEqual((status, phase), (124, 'boot-timeout'))

    def test_execution_timeout(self):
        command = ['sh', '-c', 'echo VACCEL_GUEST_UNAME Linux test x86_64; sleep 20']
        status, phase, _ = self.module.run_guest(command, self.log, 1, 0.1)
        self.assertEqual((status, phase), (124, 'execution-timeout'))
        self.assertIn('VACCEL_GUEST_UNAME', self.log.read_text())

    def test_external_failure(self):
        status, phase, _ = self.module.run_guest(['sh', '-c', 'exit 17'], self.log, 1, 1)
        self.assertEqual((status, phase), (17, 'exited'))

    def test_successful_process_is_not_itself_qualification(self):
        status, phase, _ = self.module.run_guest(['sh', '-c', 'echo incomplete'], self.log, 1, 1)
        self.assertEqual((status, phase), (0, 'exited'))
        with self.assertRaises(ValueError):
            self.module.qualify_log(self.log, 'test')

    def test_kernel_b_guest_requires_hundred_trials(self):
        result = subprocess.run(['bash', str(ROOT / 'scripts/build-guest.sh')],
                                env={**os.environ, 'VACCEL_PROFILE': 'kernel-b',
                                     'VACCEL_CONCURRENCY_TRIALS': '30'},
                                text=True, capture_output=True)
        self.assertEqual(result.returncode, 2)
        self.assertIn('at least 100 trials', result.stderr)

    def test_module_kcsan_instrumentation_symbols(self):
        with patch.object(self.module, 'capture', return_value=' U __kcsan_check_access\n U __tsan_read8'):
            self.assertTrue(self.module.kcsan_instrumented('vaccel.ko'))
        with patch.object(self.module, 'capture', return_value=' U __kcsan_check_access'):
            self.assertFalse(self.module.kcsan_instrumented('vaccel.ko'))
        with patch.object(self.module, 'capture', return_value=' U __tsan_read8'):
            self.assertFalse(self.module.kcsan_instrumented('vaccel.ko'))

    def test_release_mismatch_and_synthetic_rejected(self):
        from fixtures.guest_log import complete_log
        self.log.write_text(complete_log().replace('SYNTHETIC HARNESS FIXTURE - NOT RUNTIME EVIDENCE\n', ''))
        with self.assertRaisesRegex(ValueError, 'release'):
            self.module.qualify_log(self.log, 'different')
        summary = self.module.qualify_log(self.log, 'synthetic-test')
        self.assertEqual(summary['observed_results'], 29)
        self.log.write_text(complete_log())
        with self.assertRaisesRegex(ValueError, 'synthetic'):
            self.module.qualify_log(self.log, 'synthetic-test')

    def test_complete_evidence_uses_new_guest_despite_inherited_override(self):
        from fixtures.guest_log import complete_log
        repo = Path(self.directory.name) / 'repo'
        for directory in ('scripts', 'driver', 'kernel', 'tools'):
            (repo / directory).mkdir(parents=True)
        for name in ('run-qemu.sh', 'validate-guest-log.sh', 'extract-guest-results.py', 'guest_log.py'):
            shutil.copy(ROOT / 'scripts' / name, repo / 'scripts' / name)
        (repo / 'Makefile').write_text('host-test:\n\t@true\n')
        (repo / '.gitignore').write_text('evidence/\ndriver/*.ko\n')
        (repo / 'kernel/include/config').mkdir(parents=True)
        (repo / 'kernel/include/config/kernel.release').write_text('test\n')
        (repo / 'kernel/.config').write_text('CONFIG_CC_IS_GCC=y\n')
        (repo / 'kernel/Module.symvers').write_text('fixture')
        (repo / 'kernel/vmlinuz').write_text('candidate kernel')
        (repo / 'stale-initramfs').write_text('stale')
        fixture = repo / 'fixture.log'
        fixture.write_text(complete_log().replace('SYNTHETIC HARNESS FIXTURE', 'CONTROL PROCESS')
                           .replace('synthetic-test', 'test'))
        builder = repo / 'scripts/build-guest.sh'
        builder.write_text('#!/bin/sh\nset -eu\nmkdir -p "$GUEST_BUILD_DIR"\n'
                           'echo candidate > "$GUEST_BUILD_DIR/initramfs.cpio.gz"\n'
                           'cp "$KERNEL_IMAGE" "$GUEST_BUILD_DIR/bzImage"\n'
                           'echo candidate-module > driver/vaccel.ko\n')
        qemu = repo / 'tools/qemu-system-x86_64'
        qemu.write_text('#!/bin/sh\nif [ "$1" = --version ]; then echo control-qemu; exit; fi\n'
                        'while [ "$1" != -initrd ]; do shift; done\nshift\n'
                        'if [ "$(cat "$1")" = candidate ]; then cat "$CONTROL_LOG"; '
                        'else echo stale-initramfs-selected; fi\n')
        modinfo = repo / 'tools/modinfo'
        modinfo.write_text('#!/bin/sh\necho test\n')
        qemu.chmod(0o755)
        modinfo.chmod(0o755)
        for argv in (['git', 'init', '-q'], ['git', 'add', '.'],
                     ['git', '-c', 'user.name=Harness', '-c', 'user.email=harness@example.invalid',
                      'commit', '-qm', 'synthetic control repository']):
            subprocess.run(argv, cwd=repo, check=True, capture_output=True)
        output = repo / 'evidence'
        environment = {'KDIR': str(repo / 'kernel'), 'KERNEL_IMAGE': str(repo / 'kernel/vmlinuz'),
                       'INITRAMFS_IMAGE': str(repo / 'stale-initramfs'), 'GUEST_CC': 'gcc',
                       'COMPAT_CC': 'gcc', 'PATH': str(repo / 'tools') + os.pathsep + os.environ['PATH'],
                       'CONTROL_LOG': str(fixture)}
        with patch.object(self.module, 'ROOT', repo), patch.dict(os.environ, environment), \
             patch.object(sys, 'argv', ['runtime-validation.py', '--profile', 'ordinary', '--output', str(output)]), redirect_stdout(io.StringIO()):
            status = self.module.main()
        evidence = json.loads((output / 'evidence.json').read_text())
        self.assertEqual(status, 0, evidence.get('error'))
        self.assertEqual(evidence['gate'], 'M4_4_LOCAL_PASS')
        self.assertEqual(evidence['results']['observed_results'], 29)
        self.assertEqual(evidence['results']['concurrency']['trials'], 30)
        self.assertEqual(evidence['results']['concurrency']['shared_accepted'], 1920)
        self.assertEqual(evidence['results']['copy_fault']['retry_exactly_once'], 1)
        self.assertEqual(evidence['results']['saturation']['rejected'], 1)
        self.assertEqual(len(evidence['artifacts']), 14)
        self.assertTrue(all(len(item['sha256']) == 64 for item in evidence['artifacts'].values()))
        self.assertEqual(evidence['fault_injection']['gate'], 'M4_3_BLOCKED')
        self.assertFalse(evidence['fault_injection']['performed'])
        self.assertEqual(evidence['results']['kernel_diagnostics'], [])
        self.assertEqual(len(evidence['results']['passed_results']), 18)
        self.assertEqual(len(list((output / 'artifacts').glob('*.csv'))), 14)
        self.assertTrue((output / 'summary.md').is_file())
        self.assertEqual([entry['exit_status'] for entry in evidence['commands']], [0] * 5)


if __name__ == '__main__':
    unittest.main()
