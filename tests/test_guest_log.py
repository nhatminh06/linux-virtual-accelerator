"""Host protocol regressions; all inputs here are SYNTHETIC."""
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from fixtures.guest_log import complete_log

ROOT = Path(__file__).resolve().parents[1]
BEGIN = 'VACCEL_ARTIFACT_BEGIN /tmp/depth1-trial1.csv\n'
END = 'VACCEL_ARTIFACT_END /tmp/depth1-trial1.csv\n'
HEADER = 'mode,iteration,request_id,start_ns,end_ns,latency_ns\n'


class GuestLog(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.valid = complete_log()

    def check_log(self, text, accepted):
        with tempfile.TemporaryDirectory() as directory:
            source = Path(directory) / 'serial.log'
            source.write_text(text)
            for extractor in (False, True):
                with self.subTest(extractor=extractor):
                    command = ([sys.executable, str(ROOT / 'scripts/extract-guest-results.py'),
                                str(source), str(Path(directory) / 'artifacts')] if extractor else
                               ['bash', str(ROOT / 'scripts/validate-guest-log.sh'), str(source)])
                    result = subprocess.run(command, text=True, capture_output=True, timeout=10)
                    self.assertEqual(result.returncode == 0, accepted, result.stdout + result.stderr)
                    if extractor:
                        files = list((Path(directory) / 'artifacts').glob('*.csv'))
                        self.assertEqual(len(files), 14 if accepted else 0)
                        if accepted:
                            self.assertEqual(files[0].read_text().splitlines()[0], HEADER.strip())

    def test_complete(self):
        self.check_log(self.valid, True)

    def test_expected_trial_count_is_enforced(self):
        from scripts.guest_log import validate_log
        with tempfile.TemporaryDirectory() as directory:
            source = Path(directory) / 'serial.log'
            source.write_text(complete_log(100))
            self.assertEqual(validate_log(source, expected_profile='ordinary', expected_trials=100)[1]['concurrency']['trials'], 100)
            with self.assertRaisesRegex(ValueError, 'trial'):
                validate_log(source, expected_profile='ordinary', expected_trials=30)

    def test_explicit_profile_is_enforced(self):
        from scripts.guest_log import validate_log
        with tempfile.TemporaryDirectory() as directory:
            source = Path(directory) / 'serial.log'
            source.write_text(self.valid)
            with self.assertRaisesRegex(ValueError, 'profile'):
                validate_log(source, expected_profile='kernel-b')

    def test_explicit_kernel_a_profile(self):
        from scripts.guest_log import validate_log
        marker = ('VACCEL_INSTRUMENTATION mode=ordinary debugfs=unavailable kasan=unavailable '
                  'lockdep=unavailable fault_injection=unavailable failslab=unavailable '
                  'fail_page_alloc=unavailable fail_function=unavailable lockdep_stats=unavailable')
        kernel_a = ('VACCEL_INSTRUMENTATION mode=instrumented debugfs=mounted kasan=boot-log-required '
                    'lockdep=active lockdep_debug_locks=1 fault_injection=available failslab=available '
                    'fail_page_alloc=available fail_function=available lockdep_stats=available')
        text = self.valid.replace(marker, kernel_a).replace(
            'VACCEL_FINAL PASS failures=0',
            'VACCEL_INSTRUMENTATION_FINAL lockdep_debug_locks=1\nVACCEL_FINAL PASS failures=0')
        with tempfile.TemporaryDirectory() as directory:
            source = Path(directory) / 'serial.log'
            source.write_text(text)
            self.assertEqual(validate_log(source, 'kernel-a', 30)[1]['expected_profile'], 'kernel-a')

    def test_kcsan_profile_evidence(self):
        from scripts.guest_log import validate_log
        text = complete_log(100).replace('VACCEL_GUEST_UNAME',
            'VACCEL_PROFILE kernel-b\nVACCEL_KCSAN enabled=1 online_cpus=4 setup_watchpoints=100 '
            'data_races=0 report_races=0\nVACCEL_GUEST_UNAME', 1).replace(
            'debugfs=unavailable kasan=unavailable', 'debugfs=mounted kasan=unavailable', 1).replace(
            'VACCEL_FINAL PASS failures=0',
            'VACCEL_KCSAN_FINAL enabled=1 data_races=0 report_races=0\nVACCEL_FINAL PASS failures=0')
        with tempfile.TemporaryDirectory() as directory:
            source = Path(directory) / 'serial.log'
            source.write_text(text)
            self.assertEqual(validate_log(source, 'kernel-b', 100)[1]['kcsan']['enabled'], '1')
            for old, new in (('enabled=1 online_cpus=4', 'enabled=0 online_cpus=4'),
                             ('online_cpus=4', 'online_cpus=1'),
                             ('setup_watchpoints=100', 'setup_watchpoints=0'),
                             ('data_races=0 report_races=0', 'data_races=1 report_races=1'),
                             ('debugfs=mounted kasan=unavailable', 'debugfs=unavailable kasan=unavailable')):
                source.write_text(text.replace(old, new, 1))
                with self.subTest(old=old), self.assertRaises(ValueError):
                    validate_log(source, 'kernel-b', 100)
            source.write_text(text.replace('VACCEL_KCSAN_FINAL enabled=1 data_races=0 report_races=0',
                                            'VACCEL_KCSAN_FINAL enabled=1 data_races=1 report_races=1'))
            with self.assertRaisesRegex(ValueError, 'race'):
                validate_log(source, 'kernel-b', 100)
            source.write_text(text.replace('VACCEL_KCSAN_FINAL enabled=1 data_races=0 report_races=0\n', ''))
            with self.assertRaisesRegex(ValueError, 'missing KCSAN'):
                validate_log(source, 'kernel-b', 100)
            early_snapshot = text.replace(
                'VACCEL_KCSAN_FINAL enabled=1 data_races=0 report_races=0\n', '')
            early_snapshot = early_snapshot.replace(
                'VACCEL_GUEST_UNAME',
                'VACCEL_KCSAN_FINAL enabled=1 data_races=0 report_races=0\nVACCEL_GUEST_UNAME', 1)
            source.write_text(early_snapshot)
            with self.assertRaisesRegex(ValueError, 'preceded workload'):
                validate_log(source, 'kernel-b', 100)

    def test_real_serial_line_endings(self):
        self.check_log(self.valid.replace('\n', '\r\n'), True)

    def test_legacy_ordinary_instrumentation_marker(self):
        current = ('VACCEL_INSTRUMENTATION mode=ordinary debugfs=unavailable kasan=unavailable '
                   'lockdep=unavailable fault_injection=unavailable failslab=unavailable '
                   'fail_page_alloc=unavailable fail_function=unavailable lockdep_stats=unavailable')
        legacy = 'VACCEL_INSTRUMENTATION kasan=unavailable lockdep=active fault_injection=available failslab=available'
        self.check_log(self.valid.replace(current, legacy), True)

    def test_known_qemu_tcg_feature_warning(self):
        warning = ('qemu-system-x86_64: warning: TCG doesn\'t support requested feature: '
                   'CPUID.01H:ECX.pcid [bit 17]\n')
        self.check_log(warning + self.valid, True)

    def test_current_qemu_tcg_warning_and_kcsan_status_are_informational(self):
        warning = ("qemu-system-x86_64: warning: TCG doesn't support requested feature: "
                   'CPUID[eax=01h].ECX.pcid [bit 17]\n'
                   "qemu-system-x86_64: warning: TCG doesn't support requested feature: "
                   'CPUID[eax=07h,ecx=00h].EBX.hle [bit 4]\n')
        status = ('[    2.1] kcsan: enabled early\n'
                  '[    2.2] kcsan: strict mode configured\n'
                  '[    3.0] kcsan: selftest: 3/3 tests passed\n')
        self.check_log(warning + status + self.valid, True)

    def test_kernel_a_informational_lines(self):
        text = self.valid.replace('VACCEL_GUEST_UNAME',
            '[    0.379] kasan: KernelAddressSanitizer initialized\n'
            '[    1.014] rcu: RCU lockdep checking is enabled.\n'
            'VACCEL_GUEST_UNAME', 1)
        text = text.replace('[1.0] reboot: Power down',
                            '[1.0] lockdep_info: runtime observation unavailable\n'
                            '[1.0] reboot: Power down')
        self.check_log(text, True)

    def test_instrumented_marker_requires_active_evidence(self):
        good = ('VACCEL_INSTRUMENTATION mode=instrumented debugfs=mounted kasan=boot-log-required '
                'lockdep=active lockdep_debug_locks=1 fault_injection=available failslab=available '
                'fail_page_alloc=available fail_function=available lockdep_stats=available')
        self.check_log(self.valid.replace(
            'VACCEL_INSTRUMENTATION mode=ordinary debugfs=unavailable kasan=unavailable '
            'lockdep=unavailable fault_injection=unavailable failslab=unavailable '
            'fail_page_alloc=unavailable fail_function=unavailable lockdep_stats=unavailable', good).replace(
                'VACCEL_FINAL PASS', 'VACCEL_INSTRUMENTATION_FINAL lockdep_debug_locks=1\nVACCEL_FINAL PASS'), True)
        boot_confirmed = self.valid.replace(
            'VACCEL_GUEST_UNAME',
            '[    0.379] kasan: KernelAddressSanitizer initialized\nVACCEL_GUEST_UNAME', 1)
        ordinary = ('VACCEL_INSTRUMENTATION mode=ordinary debugfs=unavailable kasan=unavailable '
                    'lockdep=unavailable fault_injection=unavailable failslab=unavailable '
                    'fail_page_alloc=unavailable fail_function=unavailable lockdep_stats=unavailable')
        self.check_log(boot_confirmed.replace(ordinary, good).replace(
            'VACCEL_FINAL PASS', 'VACCEL_INSTRUMENTATION_FINAL lockdep_debug_locks=1\nVACCEL_FINAL PASS'), True)
        for old, field in (('debugfs=mounted', 'debugfs=unavailable'),
                           ('kasan=boot-log-required', 'kasan=runtime-status-unavailable'),
                           ('lockdep=active', 'lockdep=unavailable'),
                           ('failslab=available', 'failslab=unavailable'),
                           ('fail_page_alloc=available', 'fail_page_alloc=unavailable')):
            with self.subTest(field=field):
                self.check_log(self.valid.replace(ordinary, good.replace(old, field)).replace(
                    'VACCEL_FINAL PASS', 'VACCEL_INSTRUMENTATION_FINAL lockdep_debug_locks=1\nVACCEL_FINAL PASS'), False)
        self.check_log(self.valid.replace(
            'VACCEL_INSTRUMENTATION mode=ordinary debugfs=unavailable kasan=unavailable '
            'lockdep=unavailable fault_injection=unavailable failslab=unavailable '
            'fail_page_alloc=unavailable fail_function=unavailable lockdep_stats=unavailable', good), False)
        self.check_log(self.valid.replace(
            'VACCEL_INSTRUMENTATION mode=ordinary debugfs=unavailable kasan=unavailable '
            'lockdep=unavailable fault_injection=unavailable failslab=unavailable '
            'fail_page_alloc=unavailable fail_function=unavailable lockdep_stats=unavailable',
            good.replace('lockdep_debug_locks=1', 'lockdep_debug_locks=0')).replace(
                'VACCEL_FINAL PASS', 'VACCEL_INSTRUMENTATION_FINAL lockdep_debug_locks=1\nVACCEL_FINAL PASS'), False)

    def test_malformed_runs(self):
        cases = {
            'explicit failure': self.valid.replace('test_basic PASS', 'test_basic FAIL'),
            'missing start': self.valid.replace(BEGIN, ''),
            'missing end': self.valid.replace(END, ''),
            'duplicate start': self.valid.replace(BEGIN, BEGIN + BEGIN),
            'duplicate end': self.valid.replace(END, END + END),
            'mismatched end': self.valid.replace(END, 'VACCEL_ARTIFACT_END /tmp/wrong.csv\n'),
            'duplicate test': self.valid.replace('VACCEL_RESULT test_basic PASS\n', 'VACCEL_RESULT test_basic PASS\n' * 2),
            'missing test': self.valid.replace('VACCEL_RESULT test_basic PASS\n', ''),
            'missing new copy-fault test': self.valid.replace('VACCEL_RESULT test_copy_fault PASS\n', ''),
            'missing concurrency metrics': self.valid.replace('test_concurrent: PASS trials=30', 'test_concurrent: FAIL trials=30'),
            'inconsistent concurrency count': self.valid.replace('shared_accepted=1920', 'shared_accepted=1919'),
            'truncated': self.valid[:self.valid.index(END)],
            'missing final': self.valid.replace('VACCEL_FINAL PASS failures=0\n', ''),
            'missing shutdown': self.valid.replace('[1.0] reboot: Power down\n', ''),
            'empty artifact': self.valid[:self.valid.index(BEGIN) + len(BEGIN)] + self.valid[self.valid.index(END):],
            'header only': self.valid[:self.valid.index(HEADER) + len(HEADER)] + self.valid[self.valid.index(END):],
            'bad header': self.valid.replace(HEADER, 'bad,header\n', 1),
            'bad number': self.valid.replace('sync,0,0,1000,1010,10', 'sync,0,0,abc,1010,10', 1),
            'wrong latency': self.valid.replace('sync,0,0,1000,1010,10', 'sync,0,0,1000,1010,99', 1),
            'missing row': self.valid.replace('sync,0,0,1000,1010,10\n', '', 1),
            'duplicate row': self.valid.replace('sync,0,0,1000,1010,10\n', 'sync,0,0,1000,1010,10\n' * 2, 1),
            'unsafe path': self.valid.replace('/tmp/depth1-trial1.csv', '../../escape.csv'),
            'duplicate artifact': self.valid.replace('/tmp/depth8-trial1.csv', '/tmp/depth1-trial1.csv'),
            'kernel warning': 'WARNING: injected\n' + self.valid,
            'lockdep inversion': self.valid + '[ 9.0] INFO: lockdep is enabled\n'
                '[ 9.1] ======================================================\n'
                '[ 9.2] WARNING: possible circular locking dependency detected\n',
            'lock debugging disabled': self.valid + '[ 9.0] DEBUG_LOCKS_WARN_ON(!debug_locks)\n',
            'lockdep disabled': self.valid + '[ 9.0] lockdep is turned off\n',
            'KASAN use after free': self.valid + '[ 9.0] BUG: KASAN: use-after-free in vaccel\n',
            'KASAN out of bounds': self.valid + '[ 9.0] BUG: KASAN: slab-out-of-bounds in vaccel\n',
            'KCSAN race': self.valid + '[ 9.0] BUG: KCSAN: data-race in vaccel\n',
            'UBSAN report': self.valid + '[ 9.0] UBSAN: array-index-out-of-bounds in vaccel\n',
            'oops': self.valid + '[ 9.0] Oops: 0000 [#1] SMP\n',
            'panic': self.valid + '[ 9.0] Kernel panic - not syncing: test\n',
            'hung task': self.valid + '[ 9.0] INFO: task blocked for more than 120 seconds.\n',
            'RCU stall': self.valid + '[ 9.0] rcu: INFO: rcu_preempt detected stalls on CPUs/tasks:\n',
            'duplicate final': self.valid + 'VACCEL_FINAL PASS failures=0\n',
        }
        for name, text in cases.items():
            with self.subTest(name=name):
                self.check_log(text, False)


if __name__ == '__main__':
    unittest.main()
