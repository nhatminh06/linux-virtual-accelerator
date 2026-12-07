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
DIAGNOSTICS = re.compile(
    r'BUG:|WARNING:|Oops:|Kernel panic|KASAN:|KCSAN:|UBSAN:|'
    r'INFO: task .* blocked for more than|'
    r'possible circular locking dependency|possible recursive locking detected|'
    r'inconsistent lock state|bad unlock balance|DEBUG_LOCKS_WARN_ON|'
    r'lockdep_assert_failed|suspicious RCU usage|RCU.*suspicious|'
    r'rcu: INFO: rcu_(?:preempt|sched) detected stalls|'
    r'rcu_sched self-detected stall on CPU|RCU.*stall|'
    r'INFO: task .* hung|blocked for more than [0-9]+ seconds|'
    r'list_del corruption|list_add corruption|list corruption|'
    r'lock debugging disabled|lockdep (?:is )?(?:disabled|turned off)|'
    r'debug_locks (?:is )?(?:disabled|turned off)|'
    r'lock debugging disabled due to|BUG: MAX_LOCKDEP|BUG: MAX_STACK_TRACE_ENTRIES|'
    r'BUG: MAX_LOCKDEP_CHAIN_HLOCKS|BUG: sleeping function called from invalid context',
    re.IGNORECASE)
QEMU_TCG_FEATURE_WARNING = re.compile(
    r"qemu-system-x86_64: warning: TCG doesn't support requested feature: "
    r'CPUID(?:\.[0-9A-F]+H:[A-Z]+\.[a-z0-9_-]+|'
    r'\[eax=[0-9A-F]+h(?:,ecx=[0-9A-F]+h)?\]\.[A-Z]+\.[a-z0-9_-]+) '
    r'\[bit [0-9]+\]'
)
KCSAN_INFORMATIONAL = re.compile(
    r'^(?:\[\s*[0-9.]+\]\s*)?kcsan: (?:enabled early|strict mode configured|'
    r'selftest: [0-9]+/[0-9]+ tests passed)$', re.IGNORECASE)


def diagnostic_findings(text):
    return [{'line': number, 'text': line.strip()} for number, line in enumerate(
        text.splitlines(), 1) if DIAGNOSTICS.search(line) and
        'kasan: KernelAddressSanitizer initialized' not in line and
        not KCSAN_INFORMATIONAL.fullmatch(line.strip()) and
        not QEMU_TCG_FEATURE_WARNING.fullmatch(line.strip())]


def protocol_fields(line, prefix):
    fields = {}
    for item in line.removeprefix(prefix).split():
        key, separator, value = item.partition('=')
        if not separator or key in fields:
            raise ValueError('malformed or duplicate instrumentation field')
        fields[key] = value
    return fields


def metric_fields(line, prefix, expected):
    start = f'{prefix}: PASS '
    if not line.startswith(start):
        raise ValueError(f'malformed {prefix} metrics')
    fields = {}
    for item in line.removeprefix(start).split():
        key, separator, value = item.partition('=')
        if not separator or key in fields:
            raise ValueError(f'malformed {prefix} metrics')
        fields[key] = value
    if set(fields) != set(expected):
        raise ValueError(f'incomplete {prefix} metrics')
    return fields


def parse_concurrency(line, expected_trials=None):
    keys = ('trials', 'submitters', 'readers', 'clients', 'requests_per_trial',
            'queue_capacity', 'shared_accepted', 'shared_completed',
            'independent_accepted', 'independent_completed', 'recovery_accepted',
            'recovery_completed', 'dup_lifetime_accepted', 'dup_lifetime_completed',
            'rejected', 'duplicates', 'missing', 'unexpected', 'seeds')
    fields = metric_fields(line, 'test_concurrent', keys)
    result = {key: int(fields[key]) for key in keys if key != 'seeds'}
    start, separator, end = fields['seeds'].partition('-')
    if not separator or not re.fullmatch(r'0x[0-9a-fA-F]+', start) or \
       not re.fullmatch(r'0x[0-9a-fA-F]+', end):
        raise ValueError('malformed concurrency seed range')
    result['seeds'] = {'first': start, 'last': end}
    trials = result['trials']
    if expected_trials is not None and trials != expected_trials:
        raise ValueError('concurrency trial count does not match requested profile')
    if (trials < 30 or result['submitters'] < 2 or result['readers'] < 2 or
        result['clients'] < 2 or result['requests_per_trial'] <= 0 or
        result['requests_per_trial'] > result['queue_capacity'] or
        result['shared_accepted'] != trials * result['requests_per_trial'] or
        result['shared_completed'] != result['shared_accepted'] or
        result['independent_accepted'] != trials or
        result['independent_completed'] != result['independent_accepted'] or
        result['recovery_accepted'] != trials or
        result['recovery_completed'] != result['recovery_accepted'] or
        result['dup_lifetime_accepted'] != 1 or
        result['dup_lifetime_completed'] != 1 or result['rejected'] < 0 or
        result['duplicates'] or result['missing'] or result['unexpected'] or
        int(end, 16) != int(start, 16) + trials - 1):
        raise ValueError('inconsistent concurrency accounting')
    return result


def parse_fixed_metrics(line, prefix, expected):
    fields = metric_fields(line, prefix, expected)
    result = {key: int(value) for key, value in fields.items()}
    if result != expected:
        raise ValueError(f'inconsistent {prefix} metrics')
    return result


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


def validate_log(path, expected_profile=None, expected_trials=30):
    if expected_profile not in (None, 'ordinary', 'kernel-a', 'kernel-b') or expected_trials < 30:
        raise ValueError('invalid expected profile or trial count')
    text = Path(path).read_text(encoding='utf-8')
    text = re.sub(r'\x1b\[[0-9;?]*[A-Za-z]', '', text)
    findings = diagnostic_findings(text)
    if findings:
        raise ValueError(f'kernel diagnostic found: {findings}')
    kasan_initialized = 'kasan: KernelAddressSanitizer initialized' in text
    if not kasan_initialized and re.search(r'VACCEL_INSTRUMENTATION .*mode=instrumented', text):
        raise ValueError('instrumented run is missing KASAN initialization evidence')
    results = collections.Counter()
    artifacts = {}
    current = None
    content = []
    final = False
    shutdown = False
    guest = None
    instrumentation = None
    instrumentation_final = None
    kcsan = None
    kcsan_final = None
    profile_marker = None
    concurrency = copy_fault = saturation = None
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
        elif line.startswith('test_concurrent:'):
            if final or concurrency is not None:
                raise ValueError('duplicate or late concurrency metrics')
            concurrency = parse_concurrency(line, expected_trials)
        elif line.startswith('test_copy_fault:'):
            if final or copy_fault is not None:
                raise ValueError('duplicate or late copy-fault metrics')
            copy_fault = parse_fixed_metrics(line, 'test_copy_fault', {
                'failed_copy_retained': 1, 'retry_exactly_once': 1, 'subsequent': 1})
        elif line.startswith('test_saturation:'):
            if final or saturation is not None:
                raise ValueError('duplicate or late saturation metrics')
            saturation = parse_fixed_metrics(line, 'test_saturation', {
                'accepted': 65, 'rejected': 1, 'recovered': 1, 'pending_close': 64})
        elif line.startswith('VACCEL_RESULT '):
            parts = line.split()
            if final or len(parts) != 3 or parts[2] != 'PASS':
                raise ValueError('failed or malformed guest result')
            results[parts[1]] += 1
        elif line.startswith('VACCEL_FINAL '):
            if final or line != 'VACCEL_FINAL PASS failures=0':
                raise ValueError('failed or duplicate final result')
            if (results != EXPECTED_RESULTS or set(artifacts) != EXPECTED_ARTIFACTS or
                concurrency is None or copy_fault is None or saturation is None):
                raise ValueError('incomplete tests or artifacts before final result')
            final = True
        elif line.startswith('VACCEL_GUEST_UNAME '):
            if guest is not None or final or len(line.split()) != 4:
                raise ValueError('missing or duplicate guest identity')
            guest = line.split()[2:]
        elif line.startswith('VACCEL_INSTRUMENTATION '):
            if instrumentation is not None or final:
                raise ValueError('duplicate or late instrumentation evidence')
            if results or artifacts or concurrency is not None or copy_fault is not None or saturation is not None:
                raise ValueError('instrumentation evidence was emitted after workload start')
            fields = protocol_fields(line, 'VACCEL_INSTRUMENTATION ')
            old_fields = {'mode', 'debugfs', 'kasan', 'lockdep', 'fault_injection',
                          'failslab', 'fail_page_alloc', 'fail_function', 'lockdep_stats'}
            legacy_fields = {'kasan', 'lockdep', 'fault_injection', 'failslab'}
            if set(fields) == legacy_fields:
                if (fields['kasan'] not in ('unavailable', 'runtime-status-unavailable', 'boot-log-confirmed') or
                        fields['lockdep'] not in ('active', 'unavailable') or
                        fields['fault_injection'] not in ('available', 'unavailable') or
                        fields['failslab'] not in ('available', 'unavailable')):
                    raise ValueError('invalid legacy instrumentation evidence')
                fields['mode'] = 'ordinary'
            elif set(fields) not in (old_fields, old_fields | {'lockdep_debug_locks'}):
                raise ValueError('incomplete instrumentation evidence')
            if fields['mode'] not in ('ordinary', 'instrumented'):
                raise ValueError('invalid instrumentation mode')
            if fields['mode'] == 'instrumented' and (fields['debugfs'] != 'mounted' or
                    fields['kasan'] != 'boot-log-required' or fields['lockdep'] != 'active' or
                    fields.get('lockdep_debug_locks') != '1' or
                    not kasan_initialized or
                    any(fields[key] != 'available' for key in
                        ('fault_injection', 'failslab', 'fail_page_alloc'))):
                raise ValueError('required instrumentation is inactive')
            if fields['mode'] == 'instrumented' and fields['fail_function'] not in ('available', 'unavailable'):
                raise ValueError('invalid fail_function availability')
            instrumentation = fields
        elif line.startswith('VACCEL_INSTRUMENTATION_FINAL '):
            if instrumentation_final is not None or final or line != 'VACCEL_INSTRUMENTATION_FINAL lockdep_debug_locks=1':
                raise ValueError('inactive, duplicate, or late final instrumentation evidence')
            if (instrumentation is None or instrumentation['mode'] != 'instrumented' or
                    results != EXPECTED_RESULTS or set(artifacts) != EXPECTED_ARTIFACTS or
                    concurrency is None or copy_fault is None or saturation is None):
                raise ValueError('final instrumentation evidence preceded workload completion')
            instrumentation_final = 1
        elif line.startswith('VACCEL_KCSAN '):
            if kcsan is not None or final or results or expected_profile not in (None, 'kernel-b'):
                raise ValueError('unexpected, duplicate, or late KCSAN evidence')
            fields = protocol_fields(line, 'VACCEL_KCSAN ')
            required = {'enabled', 'online_cpus', 'setup_watchpoints', 'data_races', 'report_races'}
            if set(fields) != required or fields['enabled'] != '1':
                raise ValueError('KCSAN is inactive or evidence is incomplete')
            try:
                if int(fields['online_cpus']) < 2 or any(int(fields[key]) < 0 for key in required - {'enabled'}):
                    raise ValueError('invalid KCSAN runtime counters or CPU count')
            except ValueError as error:
                raise ValueError('invalid KCSAN runtime counters or CPU count') from error
            if int(fields['data_races']) or int(fields['report_races']):
                raise ValueError('KCSAN reported a race during clean workload')
            if int(fields['setup_watchpoints']) <= 0:
                raise ValueError('KCSAN did not instrument any runtime accesses')
            kcsan = fields
        elif line.startswith('VACCEL_KCSAN_FINAL '):
            if kcsan_final is not None or final or kcsan is None:
                raise ValueError('missing, duplicate, or late final KCSAN evidence')
            if (results != EXPECTED_RESULTS or set(artifacts) != EXPECTED_ARTIFACTS or
                    concurrency is None or copy_fault is None or saturation is None):
                raise ValueError('final KCSAN evidence preceded workload completion')
            fields = protocol_fields(line, 'VACCEL_KCSAN_FINAL ')
            if set(fields) != {'enabled', 'data_races', 'report_races'} or fields['enabled'] != '1':
                raise ValueError('KCSAN was not active after workload')
            if any(int(fields[key]) for key in ('data_races', 'report_races')):
                raise ValueError('KCSAN reported a race during clean workload')
            kcsan_final = fields
        elif line.startswith('VACCEL_PROFILE '):
            if profile_marker is not None or final or len(line.split()) != 2:
                raise ValueError('duplicate or malformed profile marker')
            profile_marker = line.split()[1]
        elif line.startswith('VACCEL_'):
            raise ValueError('unknown guest protocol marker')
        elif 'reboot: Power down' in line:
            if not final or shutdown:
                raise ValueError('unexpected shutdown')
            shutdown = True
    if current or not final or not shutdown or guest is None:
        raise ValueError('truncated guest execution or missing guest identity')
    if expected_profile is None:
        expected_profile = 'kernel-b' if kcsan is not None else (
            'kernel-a' if instrumentation and instrumentation['mode'] == 'instrumented' else 'ordinary')
    if profile_marker is not None and profile_marker != expected_profile:
        raise ValueError('guest profile does not match expected profile')
    if expected_profile == 'kernel-b' and profile_marker != 'kernel-b':
        raise ValueError('missing explicit Kernel B profile marker')
    if expected_profile == 'kernel-b' and (
            kcsan is None or kcsan_final is None or not instrumentation or
            instrumentation.get('debugfs') != 'mounted'):
        raise ValueError('missing KCSAN profile evidence')
    if expected_profile != 'kernel-b' and kcsan is not None:
        raise ValueError('KCSAN evidence does not match expected profile')
    if expected_profile == 'kernel-a' and (not instrumentation or instrumentation['mode'] != 'instrumented'):
        raise ValueError('missing Kernel A profile evidence')
    if expected_profile == 'ordinary' and instrumentation and instrumentation['mode'] == 'instrumented':
        raise ValueError('instrumented profile does not match expected ordinary profile')
    if instrumentation and instrumentation['mode'] == 'instrumented' and instrumentation_final != 1:
        raise ValueError('lockdep was not confirmed active after the workload')
    return artifacts, {'expected_results': 29, 'observed_results': sum(results.values()),
                       'passed_results': dict(results), 'concurrency': concurrency,
                       'copy_fault': copy_fault, 'saturation': saturation,
                       'kernel_diagnostics': [], 'instrumentation': instrumentation,
                       'instrumentation_final': instrumentation_final,
                       'kcsan': kcsan, 'kcsan_final': kcsan_final,
                       'expected_profile': expected_profile, 'expected_trials': expected_trials,
                       'expected_artifacts': 14, 'observed_artifacts': len(artifacts),
                       'guest_kernel_release': guest[0], 'guest_architecture': guest[1],
                       'synthetic': 'SYNTHETIC HARNESS FIXTURE' in text}
