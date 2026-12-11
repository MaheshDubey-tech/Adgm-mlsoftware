#!/usr/bin/env bash
set -euo pipefail

DIR="$(cd "$(dirname "$0")" && pwd)"
cd "$DIR"

mkdir -p "$DIR/.runtime_home/.streamlit" "$DIR/.runtime_home/.matplotlib"
export HOME="$DIR/.runtime_home"
export MPLCONFIGDIR="$DIR/.runtime_home/.matplotlib"
export STREAMLIT_BROWSER_GATHER_USAGE_STATS=false
export PYTHONPATH=".:.pydeps"

exec /opt/homebrew/bin/python3.12 -m streamlit run app.py --global.developmentMode false --server.address 0.0.0.0 --server.port 8501 --server.headless true
