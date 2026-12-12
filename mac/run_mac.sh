#!/bin/bash
# 源码运行 Mac 版（和 run.bat 对应）。第一次运行时会建好 Python 虚拟环境、编译网盘引擎。
# 需要：Python 3.13（brew install python@3.13）、Go（brew install go）；ffmpeg 建议 brew install ffmpeg
set -euo pipefail
cd "$(dirname "$0")/.."
if [ ! -x .venv/bin/python ]; then
    PYBIN=$(command -v python3.13 || true)
    [ -n "$PYBIN" ] || { echo "没有找到 Python 3.13：brew install python@3.13"; exit 1; }
    "$PYBIN" -m venv .venv
    .venv/bin/python -m pip install -U pip
    .venv/bin/python -m pip install -r requirements.txt
fi
[ -x pan/bin/pan-engine ] || mac/build_engine.sh
exec .venv/bin/python main.py "$@"
