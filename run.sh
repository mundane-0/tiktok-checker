#!/usr/bin/env bash
set -e
cd "$(dirname "$0")"

if [ ! -d ".venv" ]; then
  echo "[i] Creating Python venv..."
  python3 -m venv .venv
fi

echo "[i] Installing requirements..."
.venv/bin/pip install -r requirements.txt >/dev/null

# Create local downloads/ dir for proxy cache
mkdir -p downloads

echo "[i] Starting TikTok checker..."
echo
# No -f: scans downloads/, lists the .txt files and prompts you to pick some
.venv/bin/python main.py --download-proxies -t 50 --show-banned --show-invalid