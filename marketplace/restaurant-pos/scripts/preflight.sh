#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
python3 -m compileall -q odoo_addons edge
npm install --ignore-scripts
npm run build
