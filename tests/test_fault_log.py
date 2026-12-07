"""Synthetic scenario protocol regressions; these are not runtime evidence."""
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


class FaultLog(unittest.TestCase):
    def validate(self, scenario, target, accepted, completed, extra='', mutation=None):
        text = ('SYNTHETIC FAULT FIXTURE - NOT RUNTIME EVIDENCE\n'
                '[0.3] kasan: KernelAddressSanitizer initialized\n'
                'VACCEL_PROFILE kernel-a\n'
                'VACCEL_GUEST_UNAME Linux 6.12.92 x86_64\n'
                'VACCEL_INSTRUMENTATION mode=instrumented debugfs=mounted kasan=boot-log-required '
                'lockdep=active lockdep_debug_locks=1 fault_injection=available failslab=available '
                'fail_page_alloc=available fail_function=available lockdep_stats=available\n'
                'VACCEL_FAULT_STEP module_load=PASS\n'
                'FAULT_INJECTION: forcing a failure.\n'
                f'Call Trace:\n [<0>] {target}+0x1/0x2\n'
                f'VACCEL_FAULT scenario={scenario} target={target} errno=12 injections=1 '
                f'accepted={accepted} rejected={2 if scenario == "command" else 0} '
                f'completed={completed} recovery=PASS\n'
                'VACCEL_FAULT_STEP scenario=PASS\n'
                'VACCEL_FAULT_STEP lifecycle=PASS\n'
                'VACCEL_INSTRUMENTATION_FINAL lockdep_debug_locks=1\n'
                'VACCEL_FAULT_FINAL PASS failures=0\n'
                '[1.0] reboot: Power down\n' + extra)
        if callable(mutation):
            text = mutation(text)
        elif mutation:
            text = text.replace(*mutation)
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'fault.log'
            path.write_text(text)
            return subprocess.run([sys.executable, str(ROOT / 'scripts/validate-fault-log.py'),
                                   scenario, str(path)], text=True, capture_output=True)

    def test_client_scenario(self):
        result = self.validate('client', 'vaccel_open', 1, 1)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def test_command_scenario(self):
        result = self.validate('command', 'vaccel_submit', 65, 65)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        inlined = self.validate(
            'command', 'vaccel_submit', 65, 65,
            mutation=('vaccel_submit+0x1/0x2', 'vaccel_ioctl+0x140/0x600 [vaccel]'))
        self.assertEqual(inlined.returncode, 0, inlined.stdout + inlined.stderr)

    def test_rejects_wrong_errno_and_unattributed_fault(self):
        for mutation in (('errno=12', 'errno=5'),
                         ('Call Trace:\n [<0>] vaccel_submit', 'Call Trace:\n [<0>] kmalloc')):
            with self.subTest(mutation=mutation):
                result = self.validate('command', 'vaccel_submit', 65, 65, mutation=mutation)
                self.assertNotEqual(result.returncode, 0)

    def test_rejects_kernel_diagnostic(self):
        result = self.validate('client', 'vaccel_open', 1, 1,
                               '[1.1] BUG: KASAN: use-after-free\n')
        self.assertNotEqual(result.returncode, 0)
        rcu_stall = self.validate('client', 'vaccel_open', 1, 1,
                                  '[1.1] rcu: INFO: rcu_preempt detected stalls on CPUs/tasks:\n')
        self.assertNotEqual(rcu_stall.returncode, 0)

    def test_rejects_contradictory_unknown_and_late_markers(self):
        marker = ('VACCEL_FAULT scenario=command target=vaccel_submit errno=12 injections=1 '
                  'accepted=65 rejected=2 completed=65 recovery=PASS\n')
        cases = (
            ('contradictory final',
             ('VACCEL_FAULT_FINAL PASS failures=0',
              'VACCEL_FAULT_FINAL PASS failures=0\nVACCEL_FAULT_FINAL FAIL failures=1')),
            ('unknown marker',
             ('VACCEL_FAULT_FINAL PASS failures=0',
              'VACCEL_FAULT_FINAL PASS failures=0\nVACCEL_UNKNOWN marker=1')),
            ('late scenario marker',
             lambda text: text.replace(marker, '').replace(
                 'VACCEL_FAULT_FINAL PASS failures=0',
                 'VACCEL_FAULT_FINAL PASS failures=0\n' + marker)),
        )
        for name, mutation in cases:
            with self.subTest(name=name):
                result = self.validate('command', 'vaccel_submit', 65, 65, mutation=mutation)
                self.assertNotEqual(result.returncode, 0)

    def test_rejects_duplicate_fields_and_malformed_known_markers(self):
        cases = (
            ('duplicate recovery',
             ('recovery=PASS', 'recovery=FAIL recovery=PASS')),
            ('duplicate mode',
             ('mode=instrumented', 'mode=ordinary mode=instrumented')),
            ('empty final marker',
             ('VACCEL_FAULT_FINAL PASS failures=0',
              'VACCEL_FAULT_FINAL PASS failures=0\nVACCEL_FAULT_FINAL ')),
            ('empty fault marker', lambda text: text.replace(
                'VACCEL_FAULT scenario=', 'VACCEL_FAULT \nVACCEL_FAULT scenario=', 1)),
            ('duplicate profile', lambda text: text.replace(
                'VACCEL_PROFILE kernel-a',
                'VACCEL_PROFILE kernel-a\nVACCEL_PROFILE ordinary')),
            ('unsupported profile',
             ('VACCEL_PROFILE kernel-a', 'VACCEL_PROFILE kernel-b')),
            ('empty instrumentation marker', lambda text: text.replace(
                'VACCEL_INSTRUMENTATION mode=', 'VACCEL_INSTRUMENTATION \nVACCEL_INSTRUMENTATION mode=', 1)),
            ('malformed guest identity',
             ('VACCEL_GUEST_UNAME Linux 6.12.92 x86_64',
              'VACCEL_GUEST_UNAME Linux 6.12.92 x86_64\nVACCEL_GUEST_UNAME garbage')),
        )
        for name, mutation in cases:
            with self.subTest(name=name):
                result = self.validate('command', 'vaccel_submit', 65, 65, mutation=mutation)
                self.assertNotEqual(result.returncode, 0)


if __name__ == '__main__':
    unittest.main()
