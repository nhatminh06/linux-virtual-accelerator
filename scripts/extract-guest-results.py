#!/usr/bin/env python3
import sys
from pathlib import Path

from guest_log import validate_log

if len(sys.argv) not in (3, 5):
    raise SystemExit(f'usage: {sys.argv[0]} QEMU_LOG OUTPUT_DIR [PROFILE TRIALS]')
try:
    artifacts, _ = validate_log(sys.argv[1], sys.argv[3] if len(sys.argv) == 5 else None,
                                int(sys.argv[4]) if len(sys.argv) == 5 else 30)
    output = Path(sys.argv[2])
    # Validate every artifact before creating output; refuse to overwrite evidence.
    if any((output / Path(name).name).exists() for name in artifacts):
        raise ValueError('output artifacts already exist; use a fresh directory')
    output.mkdir(parents=True, exist_ok=True)
    for name, body in artifacts.items():
        with (output / Path(name).name).open('x', encoding='utf-8') as target:
            target.write(body)
except (OSError, ValueError) as error:
    raise SystemExit(f'artifact extraction: FAIL: {error}')
print(f'extracted {len(artifacts)} validated artifacts to {output}')
