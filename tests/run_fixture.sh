#!/usr/bin/env bash
# Offline test: runs the whole pipeline and builds the site from SYNTHETIC data in a
# throwaway copy, so nothing synthetic can land in this repository's data/ or site/data/.
set -euo pipefail
here="$(cd "$(dirname "$0")/.." && pwd)"
tmp="$(mktemp -d)"
cp -r "$here/code" "$here/config" "$here/site" "$tmp/"
mkdir -p "$tmp/data" "$tmp/tests"
cp "$here/tests/make_fixture.py" "$tmp/tests/"
rm -f "$tmp/config/reports.json"
cd "$tmp"
python3 tests/make_fixture.py
export MARS_FIXTURE="$tmp/tests/fixtures"
python3 code/01_discover.py
python3 code/02_fetch.py --end 2026-12-18 > /dev/null
python3 code/03_build.py --asof 2026-12-18
python3 code/04_qa.py
python3 code/05_site.py
echo "FIXTURE_DIR=$tmp"
