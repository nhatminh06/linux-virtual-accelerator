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

    def test_real_serial_line_endings(self):
        self.check_log(self.valid.replace('\n', '\r\n'), True)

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
            'duplicate final': self.valid + 'VACCEL_FINAL PASS failures=0\n',
        }
        for name, text in cases.items():
            with self.subTest(name=name):
                self.check_log(text, False)


if __name__ == '__main__':
    unittest.main()
