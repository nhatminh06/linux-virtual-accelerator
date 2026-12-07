#!/usr/bin/env python3
"""Fail-closed validator for a single disposable failslab scenario."""
import re
import sys
from pathlib import Path

from guest_log import diagnostic_findings


def marker_fields(value):
	fields = {}
	for item in value.split():
		key, separator, field_value = item.partition('=')
		if not separator or key in fields:
			raise ValueError('malformed or duplicate protocol field')
		fields[key] = field_value
	if not fields:
		raise ValueError('empty protocol marker')
	return fields


def validate(scenario, path):
	if scenario not in ('client', 'command'):
		raise ValueError('scenario must be client or command')
	text = Path(path).read_text(encoding='utf-8')
	allowed = ('VACCEL_PROFILE ', 'VACCEL_GUEST_UNAME ', 'VACCEL_INSTRUMENTATION ', 'VACCEL_FAULT ',
	           'VACCEL_FAULT_STEP ', 'VACCEL_INSTRUMENTATION_FINAL ', 'VACCEL_FAULT_FINAL ')
	for line in text.splitlines():
		if not line.startswith('VACCEL_'):
			continue
		if not line.startswith(allowed):
			raise ValueError(f'unknown protocol marker: {line}')
		if line.startswith('VACCEL_GUEST_UNAME ') and not re.fullmatch(
		        r'VACCEL_GUEST_UNAME Linux \S+ \S+', line):
			raise ValueError('malformed guest identity marker')
		if line.startswith('VACCEL_INSTRUMENTATION '):
			marker_fields(line.removeprefix('VACCEL_INSTRUMENTATION '))
		if line.startswith('VACCEL_FAULT '):
			marker_fields(line.removeprefix('VACCEL_FAULT '))
		if line.startswith('VACCEL_FAULT_STEP ') and line not in (
		        'VACCEL_FAULT_STEP module_load=PASS', 'VACCEL_FAULT_STEP scenario=PASS',
		        'VACCEL_FAULT_STEP lifecycle=PASS'):
			raise ValueError('malformed fault step marker')
		if line.startswith('VACCEL_INSTRUMENTATION_FINAL ') and line != \
		        'VACCEL_INSTRUMENTATION_FINAL lockdep_debug_locks=1':
			raise ValueError('malformed final instrumentation marker')
		if line.startswith('VACCEL_FAULT_FINAL ') and line != 'VACCEL_FAULT_FINAL PASS failures=0':
			raise ValueError('fault scenario final marker is not a clean PASS')
	synthetic = 'SYNTHETIC FAULT FIXTURE' in text
	findings = diagnostic_findings(text)
	if findings:
		raise ValueError(f'kernel diagnostic found: {findings}')
	if text.count('kasan: KernelAddressSanitizer initialized') != 1:
		raise ValueError('missing or duplicate KASAN initialization')
	profiles = re.findall(r'^VACCEL_PROFILE (\S+)$', text, re.M)
	if len(profiles) != 1 or profiles[0] not in ('ordinary', 'kernel-a'):
		raise ValueError('missing, duplicate, or unsupported guest profile')
	unames = re.findall(r'^VACCEL_GUEST_UNAME Linux (\S+) (\S+)$', text, re.M)
	if unames != [('6.12.92', 'x86_64')]:
		raise ValueError('unexpected guest kernel identity')
	markers = re.findall(r'^VACCEL_INSTRUMENTATION (.+)$', text, re.M)
	if len(markers) != 1:
		raise ValueError('missing or duplicate instrumentation evidence')
	fields = marker_fields(markers[0])
	if (set(fields) != {'mode', 'debugfs', 'kasan', 'lockdep', 'lockdep_debug_locks',
	                   'fault_injection', 'failslab',
	                   'fail_page_alloc', 'fail_function', 'lockdep_stats'} or
	    fields.get('mode') != 'instrumented' or fields.get('debugfs') != 'mounted' or
	    fields.get('kasan') != 'boot-log-required' or fields.get('lockdep') != 'active' or
	    fields.get('lockdep_debug_locks') != '1' or
	    fields.get('fault_injection') != 'available' or fields.get('failslab') != 'available' or
	    fields.get('fail_page_alloc') != 'available'):
		raise ValueError('required instrumentation is inactive')
	target = 'vaccel_open' if scenario == 'client' else 'vaccel_submit'
	expected = {'scenario': scenario, 'target': target, 'errno': '12', 'injections': '1',
	            'accepted': '1' if scenario == 'client' else '65',
	            'rejected': '0' if scenario == 'client' else '2',
	            'completed': '1' if scenario == 'client' else '65', 'recovery': 'PASS'}
	actual = re.findall(r'^VACCEL_FAULT (.+)$', text, re.M)
	if len(actual) != 1 or marker_fields(actual[0]) != expected:
		raise ValueError('fault target, errno, budget, accounting, or recovery did not match')
	if text.count('FAULT_INJECTION: forcing a failure.') != 1:
		raise ValueError('expected exactly one injected allocation failure')
	fault_at = text.index('FAULT_INJECTION: forcing a failure.')
	trace = text[fault_at:fault_at + 4096]
	# shortcut: optimized GCC inlines vaccel_submit into vaccel_ioctl; remap this site if compiler output changes.
	target_frame = (r'\bvaccel_open\+0x[0-9a-fA-F]+' if scenario == 'client' else
	                r'\b(?:vaccel_submit\+0x[0-9a-fA-F]+|vaccel_ioctl\+0x140/0x600 \[vaccel\])')
	if not re.search(target_frame, trace):
		raise ValueError(f'fault stack does not attribute failure to {target}')
	steps = re.findall(r'^VACCEL_FAULT_STEP (.+)$', text, re.M)
	if steps != ['module_load=PASS', 'scenario=PASS', 'lifecycle=PASS']:
		raise ValueError('fault scenario or lifecycle failed')
	fault_finals = re.findall(r'^VACCEL_FAULT_FINAL .+$', text, re.M)
	instrumentation_finals = re.findall(r'^VACCEL_INSTRUMENTATION_FINAL .+$', text, re.M)
	if (fault_finals != ['VACCEL_FAULT_FINAL PASS failures=0'] or
	    instrumentation_finals != ['VACCEL_INSTRUMENTATION_FINAL lockdep_debug_locks=1'] or
	    text.count('reboot: Power down') != 1):
		raise ValueError('fault run did not finish and shut down cleanly')
	ordered = ['VACCEL_INSTRUMENTATION ', 'VACCEL_FAULT_STEP module_load=PASS',
	           'FAULT_INJECTION: forcing a failure.', 'VACCEL_FAULT scenario=',
	           'VACCEL_FAULT_STEP scenario=PASS', 'VACCEL_FAULT_STEP lifecycle=PASS',
	           'VACCEL_INSTRUMENTATION_FINAL lockdep_debug_locks=1',
	           'VACCEL_FAULT_FINAL PASS failures=0', 'reboot: Power down']
	positions = [text.index(marker) for marker in ordered]
	if positions != sorted(positions):
		raise ValueError('fault protocol markers are out of order')
	return {'scenario': scenario, 'synthetic': synthetic, 'target': target,
	        'errno': 'ENOMEM', 'injected_allocations': 1,
	        'accepted': int(expected['accepted']), 'rejected': int(expected['rejected']),
	        'completed': int(expected['completed']), 'recovery': 'PASS',
	        'kernel_diagnostics': []}


if __name__ == '__main__':
	try:
		if len(sys.argv) != 3:
			raise ValueError('usage: validate-fault-log.py client|command SERIAL_LOG')
		result = validate(sys.argv[1], sys.argv[2])
	except (OSError, ValueError) as error:
		print(f'fault log validation: FAIL: {error}', file=sys.stderr)
		sys.exit(1)
	print(f"fault log validation: PASS ({result['scenario']})")
