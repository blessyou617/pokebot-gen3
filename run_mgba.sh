#!/bin/bash
# AI Trainer Live 启动脚本
# 设置库路径并运行

export DYLD_LIBRARY_PATH="/opt/homebrew/Cellar/mgba/0.10.5_2/lib:$DYLD_LIBRARY_PATH"

cd "$(dirname "$0")"
python3 pokebot.py "$@"
