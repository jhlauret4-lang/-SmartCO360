#!/usr/bin/env bash
set -euo pipefail
: "${ODOO_BIN:?Path to pinned Odoo 20 odoo-bin}" "${ODOO_CONF:?Odoo configuration}" "${ODOO_TEST_DB:?Dedicated disposable test database}" "${ODOO_ADDONS_PATH:?Native addons paths}"
[[ "$ODOO_TEST_DB" == smartco_test_* ]] || { echo 'Refusing non-test database'; exit 1; }
root=$(cd "$(dirname "$0")/.." && pwd)
"$ODOO_BIN" --version | grep -E '20\.0' || { echo 'Expected Odoo 20'; exit 1; }
"$ODOO_BIN" -c "$ODOO_CONF" -d "$ODOO_TEST_DB" --addons-path="$ODOO_ADDONS_PATH,$root/odoo_addons" -i smartco_pos_core --test-enable --test-tags /smartco_pos_core --stop-after-init
