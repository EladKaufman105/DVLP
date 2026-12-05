#!/usr/bin/env bash
# Retired: the web source lives in web/ now. This only rebuilds the Android assets from it.
echo "sync-web.sh is retired: building from web/ (an argument is ignored)" >&2
exec "$(dirname "$0")/build.sh" android
