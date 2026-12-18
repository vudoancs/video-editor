#!/bin/sh
set -eu
cd "$(dirname "$0")"
export PATH="/opt/homebrew/bin:/usr/local/bin:$PATH"
python3 build_macos.py
dest=$(mktemp -d "$PWD/Frame-build.XXXXXX")
ditto -x -k Frame-macOS.zip "$dest"
echo "$dest/Frame.app"
open -R "$dest/Frame.app"
open "$dest/Frame.app"
