"""Exercise the real Make recipes without loading a kernel module."""
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


class MakeFailures(unittest.TestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        self.addCleanup(self.directory.cleanup)
        self.work = Path(self.directory.name)
        (self.work / 'tests').mkdir()
        shutil.copy(ROOT / 'Makefile', self.work / 'Makefile')
        shutil.copy(ROOT / 'tests/Makefile', self.work / 'tests/Makefile')

    def run_suite(self, failed=None, nested=False, device='/dev/null'):
        for i in range(3):
            script = self.work / 'tests' / f'case{i}'
            script.write_text(f'#!/bin/sh\necho {i} >> "{self.work}/ran"\nexit {37 if i == failed else 0}\n')
            script.chmod(0o755)
        command = ['make', '--no-print-directory']
        command += ['test', f'VACCEL_DEVICE={device}'] if nested else ['-C', 'tests', 'run']
        result = subprocess.run(command + ['TESTS=case0 case1 case2'], cwd=self.work,
                                text=True, capture_output=True, timeout=10)
        ran = self.work / 'ran'
        observed = ran.read_text().splitlines() if ran.exists() else []
        return result, observed

    def test_all_succeed(self):
        result, ran = self.run_suite()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(ran, ['0', '1', '2'])

    def test_each_failure_stops_and_preserves_recipe_status(self):
        for failed in range(3):
            with self.subTest(failed=failed):
                (self.work / 'ran').unlink(missing_ok=True)
                result, ran = self.run_suite(failed)
                self.assertEqual(result.returncode, 2)
                self.assertIn('Error 37', result.stderr)
                self.assertEqual(ran, [str(i) for i in range(failed + 1)])

    def test_nested_success(self):
        result, ran = self.run_suite(nested=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(ran, ['0', '1', '2'])

    def test_available_device_failure_is_not_blocked(self):
        result, ran = self.run_suite(1, nested=True)
        self.assertEqual(result.returncode, 2)
        self.assertIn('Error 37', result.stderr)
        self.assertNotIn('BLOCKED', result.stdout + result.stderr)
        self.assertEqual(ran, ['0', '1'])

    def test_unavailable_device_does_not_run_tests(self):
        result, ran = self.run_suite(nested=True, device=str(self.work / 'absent'))
        self.assertEqual(result.returncode, 2)
        self.assertIn('BLOCKED', result.stdout + result.stderr)
        self.assertEqual(ran, [])


if __name__ == '__main__':
    unittest.main()
