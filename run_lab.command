#!/bin/bash
# Double-clickable launcher (macOS) - NormalObjects Creative Complaint Handler.
# Runs all four sample complaints with a fixed seed so the tool output is reproducible.
cd "$(dirname "$0")" || exit 1

# bootcamp-env is the standing environment for Ironhack labs. The notebook is pinned
# to the matching Jupyter kernel, so script and notebook run the same interpreter.
PY=/opt/homebrew/Caskroom/miniconda/base/envs/bootcamp-env/bin/python
[ -x "$PY" ] || PY=$(command -v python3)

if [ ! -x "$PY" ]; then
    echo "[fail] no Python found. Expected the bootcamp-env conda environment."
    read -r -p "Press Return to close."
    exit 1
fi

"$PY" normalobjects_langchain.py --seed 42
status=$?
echo
echo "[exit $status]"
read -r -p "Press Return to close."
exit $status
