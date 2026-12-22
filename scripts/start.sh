#!/usr/bin/env sh
# Start the built single-process app. Run the README setup commands once first.
set -eu
cd "$(dirname "$0")/.."
if [ ! -x .venv/bin/python ] || [ ! -f frontend/dist/index.html ]; then
  echo "Complete the setup/build commands in README.md first."
  exit 1
fi
exec .venv/bin/python -m uvicorn app.main:app --host 127.0.0.1 --port "${PORT:-8000}" --workers 1
