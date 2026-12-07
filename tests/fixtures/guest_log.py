"""Deterministic SYNTHETIC serial fixture; never driver runtime evidence."""


def complete_log():
    lines = ['SYNTHETIC HARNESS FIXTURE - NOT RUNTIME EVIDENCE',
             'VACCEL_GUEST_UNAME Linux synthetic-test x86_64']
    names = ['module_load', 'device_node', 'test_basic', 'test_async',
             'test_concurrent', 'test_invalid', 'test_compat32', 'test_copy_fault', 'module_unload',
             'delayed_module_load', 'test_saturation', 'delayed_module_unload',
             'load_unload_20', 'benchmark_module_load']
    names += ['benchmark'] * 12
    names += ['benchmark_multiclient_1', 'benchmark_multiclient_2', 'benchmark_module_unload']
    lines += [f'VACCEL_RESULT {name} PASS' for name in names]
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
