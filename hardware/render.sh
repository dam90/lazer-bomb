#!/bin/sh
# Rebuilds wiring.svg and wiring.png (the PNG needs Google Chrome on macOS).
set -e
cd "$(dirname "$0")"
python3 draw_wiring.py
p=$(mktemp -d); trap 'rm -rf "$p"' EXIT
"/Applications/Google Chrome.app/Contents/MacOS/Google Chrome" --headless --disable-gpu --user-data-dir="$p" --hide-scrollbars --force-device-scale-factor=1.5 --window-size=1500,1080 --screenshot="$PWD/wiring.png" "file://$PWD/wiring.svg"
