#!/usr/bin/env bash
# Unattended run: investigates every domain in discovery/website_list.txt
# that has not been checked in the last 7 days, then exits.
#
# Exit codes: 0 all good, 1 some domains failed, 2 setup problem.
set -euo pipefail

cd "$(dirname "$0")/.."

if [ -f .venv/bin/activate ]; then
    # shellcheck disable=SC1091
    source .venv/bin/activate
fi

exec python main.py --yes "$@"
