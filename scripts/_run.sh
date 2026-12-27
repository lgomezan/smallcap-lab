#!/usr/bin/env bash
# Finds Python 3.12+ and runs scripts/tasks.py. Used by dev.sh, check.sh and user.sh.
set -euo pipefail
here="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
for candidate in python3 python3.14 python3.13 python3.12 python; do
  if command -v "$candidate" >/dev/null 2>&1 &&
    "$candidate" -c 'import sys; sys.exit(sys.version_info < (3, 12))' >/dev/null 2>&1; then
    exec "$candidate" "$here/tasks.py" "$@"
  fi
done
echo "ERROR: hace falta Python 3.12 o superior: https://www.python.org/downloads/" >&2
exit 1
