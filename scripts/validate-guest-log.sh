#!/usr/bin/env bash
set -euo pipefail
root="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
python3 - "${root}" "${1:?usage: $0 QEMU_LOG [PROFILE] [TRIALS]}" "${2:-}" "${3:-30}" <<'PY'
import sys
sys.path.insert(0, sys.argv[1])
from guest_log import validate_log
try:
    _, summary = validate_log(sys.argv[2], sys.argv[3] or None, int(sys.argv[4]))
except (OSError, ValueError) as error:
    raise SystemExit(f"guest log validation: FAIL: {error}")
print(f"guest log validation: PASS ({summary['observed_results']} results, {summary['observed_artifacts']} artifacts)")
PY
