#!/bin/bash
set -eu
cd "$(dirname "$0")/.."
source .sandbox/venv/bin/activate
export UV_CACHE_DIR=$PWD/.sandbox/cache
db=.sandbox/school/school.sqlite
if [ -f "$db" ]; then mv "$db" "$db.saved" || exit 1; fi
cleanup() { ./sandbox.sh stop; if [ -f "$db.saved" ]; then mv "$db.saved" "$db"; fi; }
trap cleanup EXIT
for phase in install reinstall removed restored; do
 if [ "$phase" = removed ]; then
   cp demo/removed.py .sandbox/school/app.py
   uv pip uninstall tornado-plandalf
 else
   cp -R demo/. .sandbox/school/
   uv pip install --reinstall-package tornado-plandalf dist/*.whl
 fi
 ./sandbox.sh start
 python tests/http_check.py "$phase"
 ./sandbox.sh stop
done
