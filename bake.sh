#!/bin/bash
# 用法：./bake.sh 輸出資料夾 取樣
export PYTHONIOENCODING=utf-8 PYTHONUTF8=1
"${BLENDER:-/c/Program Files/Blender Foundation/Blender 5.3/blender.exe}" -b --factory-startup out/ES300h.blend -P blender/bake.py -- "$1" "$2" 2>&1 | grep -v "^Blender\|^$\|Info:"
