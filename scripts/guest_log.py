"""Validate the complete PID 1 serial protocol before trusting its artifacts."""
import collections
import csv
import io
from pathlib import Path
import re

EXPECTED_RESULTS = collections.Counter({
    'module_load': 1, 'device_node': 1, 'test_basic': 1, 'test_async': 1,
    'test_concurrent': 1, 'test_invalid': 1, 'test_compat32': 1, 'test_copy_fault': 1,
    'module_unload': 1, 'delayed_module_load': 1, 'test_saturation': 1,
    'delayed_module_unload': 1, 'load_unload_20': 1,
    'benchmark_module_load': 1, 'benchmark': 12,
    'benchmark_multiclient_1': 1, 'benchmark_multiclient_2': 1,
    'benchmark_module_unload': 1,
})
EXPECTED_ARTIFACTS = {
    f'/tmp/depth{depth}-trial{trial}.csv'
    for depth in (1, 8, 32, 64) for trial in (1, 2, 3)
} | {'/tmp/multiclient-1.csv', '/tmp/multiclient-2.csv'}
HEADER = ['mode', 'iteration', 'request_id', 'start_ns', 'end_ns', 'latency_ns']


def validate_csv(content):
    rows = csv.reader(io.StringIO(content), strict=True)
    if next(rows, None) != HEADER:
        raise ValueError('missing or malformed benchmark header')
    counts = collections.Counter()
    requests = set()
    for row in rows:
        if len(row) != 6 or row[0] not in ('sync', 'async'):
            raise ValueError('malformed benchmark row')
        mode = row[0]
        if any(not re.fullmatch(r'[0-9]+', value) for value in row[1:]):
            raise ValueError('benchmark fields must be unsigned decimal integers')
        iteration, request, start, end, latency = map(int, row[1:])
        if iteration != counts[mode] or start <= 0 or end <= start or latency != end - start:
            raise ValueError('invalid benchmark iteration or timestamps')
        if mode == 'sync' and request != 0:
            raise ValueError('invalid synchronous request ID')
        if mode == 'async':
            if request == 0 or request in requests:
                raise ValueError('invalid or duplicate asynchronous request ID')
            requests.add(request)
        counts[mode] += 1
    if counts != {'sync': 1000, 'async': 1000}:
        raise ValueError(f'expected 1000 sync and 1000 async rows, found {dict(counts)}')


def validate_log(path):
    text = Path(path).read_text(encoding='utf-8')
    text = re.sub(r'\x1b\[[0-9;?]*[A-Za-z]', '', text)
    if re.search(r'BUG:|WARNING:|Oops:|Kernel panic|KASAN:|KCSAN:|UBSAN:|lockdep', text):
        raise ValueError('kernel diagnostic found')
    results = collections.Counter()
    artifacts = {}
    current = None
    content = []
    final = False
    shutdown = False
    guest = None
    for line in text.splitlines():
        if line.startswith('VACCEL_ARTIFACT_BEGIN '):
            name = line.removeprefix('VACCEL_ARTIFACT_BEGIN ')
            if current or final or name not in EXPECTED_ARTIFACTS or name in artifacts:
                raise ValueError('unexpected, duplicate, or nested artifact start')
            current, content = name, []
        elif line.startswith('VACCEL_ARTIFACT_END '):
            if current is None or line != f'VACCEL_ARTIFACT_END {current}':
                raise ValueError('missing or mismatched artifact end')
            body = '\n'.join(content) + '\n'
            validate_csv(body)
            artifacts[current] = body
            current = None
        elif current:
            content.append(line)
        elif line.startswith('VACCEL_RESULT '):
            parts = line.split()
            if final or len(parts) != 3 or parts[2] != 'PASS':
                raise ValueError('failed or malformed guest result')
            results[parts[1]] += 1
        elif line.startswith('VACCEL_FINAL '):
            if final or line != 'VACCEL_FINAL PASS failures=0':
                raise ValueError('failed or duplicate final result')
            if results != EXPECTED_RESULTS or set(artifacts) != EXPECTED_ARTIFACTS:
                raise ValueError('incomplete tests or artifacts before final result')
            final = True
        elif line.startswith('VACCEL_GUEST_UNAME '):
            if guest is not None or final or len(line.split()) != 4:
                raise ValueError('missing or duplicate guest identity')
            guest = line.split()[2:]
        elif line.startswith('VACCEL_'):
            raise ValueError('unknown guest protocol marker')
        elif 'reboot: Power down' in line:
            if not final or shutdown:
                raise ValueError('unexpected shutdown')
            shutdown = True
    if current or not final or not shutdown or guest is None:
        raise ValueError('truncated guest execution or missing guest identity')
    return artifacts, {'expected_results': 29, 'observed_results': sum(results.values()),
                       'expected_artifacts': 14, 'observed_artifacts': len(artifacts),
                       'guest_kernel_release': guest[0], 'guest_architecture': guest[1],
                       'synthetic': 'SYNTHETIC HARNESS FIXTURE' in text}
