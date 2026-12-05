#!/usr/bin/env bash
# Builds every target from web/ (the only source): android assets, dist/pwa, dist/artifact.
# Usage: tools/build.sh [android|pwa|artifact|all ...]
set -euo pipefail
exec python3 "$(dirname "$0")/build.py" "$@"
