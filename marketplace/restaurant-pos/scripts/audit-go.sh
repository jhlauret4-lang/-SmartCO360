#!/usr/bin/env bash
set -euo pipefail
: "${ODOO_BIN:?}" "${ODOO_CONF:?}" "${ODOO_TEST_DB:?}" "${ODOO_ADDONS_PATH:?}"
[[ "$ODOO_TEST_DB" == smartco_test_* ]] || { echo 'Staging database required'; exit 1; }
root=$(cd "$(dirname "$0")/.." && pwd)
"$ODOO_BIN" --version | grep -E '20\.0'
python3 - "$root/scripts/audit-go.py" <<'PY' | "$ODOO_BIN" shell -c "$ODOO_CONF" -d "$ODOO_TEST_DB" --addons-path="$ODOO_ADDONS_PATH,$root/odoo_addons" --no-http
import sys
p=sys.argv[1]
print(f'exec(compile(open({p!r}).read(), {p!r}, "exec"), {{"env": env, "__file__": {p!r}}})')
PY
