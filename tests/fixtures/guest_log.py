"""Deterministic SYNTHETIC serial fixture; never driver runtime evidence."""


def complete_log(trials=30):
    lines = ['SYNTHETIC HARNESS FIXTURE - NOT RUNTIME EVIDENCE',
             '[    0.379] kasan: KernelAddressSanitizer initialized',
             'VACCEL_GUEST_UNAME Linux synthetic-test x86_64',
             'VACCEL_INSTRUMENTATION mode=ordinary debugfs=unavailable kasan=unavailable '
             'lockdep=unavailable fault_injection=unavailable failslab=unavailable '
             'fail_page_alloc=unavailable fail_function=unavailable lockdep_stats=unavailable']
    names = ['module_load', 'device_node', 'test_basic', 'test_async',
             'test_concurrent', 'test_invalid', 'test_compat32', 'test_copy_fault', 'module_unload',
             'delayed_module_load', 'test_saturation', 'delayed_module_unload',
             'load_unload_20', 'benchmark_module_load']
    names += ['benchmark'] * 12
    names += ['benchmark_multiclient_1', 'benchmark_multiclient_2', 'benchmark_module_unload']
    metrics = {
        'test_concurrent': f'test_concurrent: PASS trials={trials} submitters=4 readers=4 clients=2 '
                           'requests_per_trial=64 queue_capacity=64 '
                           f'shared_accepted={trials * 64} shared_completed={trials * 64} independent_accepted={trials} '
                           f'independent_completed={trials} recovery_accepted={trials} recovery_completed={trials} '
                           'dup_lifetime_accepted=1 dup_lifetime_completed=1 rejected=0 '
                           f'duplicates=0 missing=0 unexpected=0 seeds=0x5eed0000-0x{0x5eed0000 + trials - 1:x}',
        'test_copy_fault': 'test_copy_fault: PASS failed_copy_retained=1 retry_exactly_once=1 subsequent=1',
        'test_saturation': 'test_saturation: PASS accepted=65 rejected=1 recovered=1 pending_close=64',
    }
    for name in names:
        if name in metrics:
            lines.append(metrics[name])
        lines.append(f'VACCEL_RESULT {name} PASS')
    paths = [f'/tmp/depth{depth}-trial{trial}.csv'
             for trial in (1, 2, 3) for depth in (1, 8, 32, 64)]
    paths += ['/tmp/multiclient-1.csv', '/tmp/multiclient-2.csv']
    for path in paths:
        lines += [f'VACCEL_ARTIFACT_BEGIN {path}',
                  'mode,iteration,request_id,start_ns,end_ns,latency_ns']
        for mode in ('sync', 'async'):
            for i in range(1000):
                start = 1000 + i * 100
                request = i + 1 if mode == 'async' else 0
                lines.append(f'{mode},{i},{request},{start},{start + 10},10')
        lines.append(f'VACCEL_ARTIFACT_END {path}')
    lines += ['VACCEL_FINAL PASS failures=0', '[1.0] reboot: Power down']
    return '\n'.join(lines) + '\n'


if __name__ == '__main__':
    print(complete_log(), end='')
