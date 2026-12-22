#!/bin/bash
export PYTHONIOENCODING=utf-8 PYTHONUTF8=1
# 重建整台車與車庫，存成 out/ES300h.blend
"${BLENDER:-/c/Program Files/Blender Foundation/Blender 5.3/blender.exe}" -b --factory-startup -P blender/build.py -- out/ES300h.blend "${TMPDIR:-${TEMP:-/tmp}}" 2>&1 | grep -v "^Blender\|^$\|Info:" | tail -15
