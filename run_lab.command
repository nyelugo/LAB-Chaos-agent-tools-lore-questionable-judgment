#!/bin/bash
# Double-clickable launcher (macOS) - NormalObjects Creative Complaint Handler.
# Runs all four sample complaints with a fixed seed so the tool output is reproducible.
cd "$(dirname "$0")" || exit 1

# ~/.venvs/labs first: it is what the `python3` Jupyter kernel resolves to, so the
# notebook and this launcher run the same interpreter. bootcamp-env is the fallback.
PY="$HOME/.venvs/labs/bin/python"
[ -x "$PY" ] || PY=/opt/homebrew/Caskroom/miniconda/base/envs/bootcamp-env/bin/python
[ -x "$PY" ] || PY=$(command -v python3)

if [ ! -x "$PY" ]; then
    echo "[fail] no Python found. Expected ~/.venvs/labs or the bootcamp-env conda env."
    read -r -p "Press Return to close."
    exit 1
fi

"$PY" normalobjects_langchain.py --seed 42
status=$?
echo
echo "[exit $status]"
read -r -p "Press Return to close."
exit $status
