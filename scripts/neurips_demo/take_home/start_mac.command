#!/bin/bash
# MycoWave demo: double-click to start it on this Mac, or in Terminal type  bash  and a space, drag this file in,
# and press Return. It finds a Python 3.10 or newer and runs app/start_demo.py with it.
cd "$(dirname "$0")" || exit 1
if [ ! -f app/start_demo.py ]; then
  echo
  echo "  The app folder is not next to this file. Unzip the whole download first,"
  echo "  then start this file from inside the unzipped folder."
  echo
  exit 1
fi

ok() { "$1" -c 'import sys; sys.exit(0 if sys.version_info >= (3, 10) else 1)' >/dev/null 2>&1; }

cands=()
p=$(command -v python3 2>/dev/null)
# a Mac without Apple's command line tools has a /usr/bin/python3 that only offers to install them: skip that one
# (on Linux /usr/bin/python3 is a real Python, so this file starts the demo there too)
if [ -n "$p" ] && { [ "$p" != /usr/bin/python3 ] || [ "$(uname)" != Darwin ] || xcode-select -p >/dev/null 2>&1; }
then cands+=("$p"); fi
for c in /opt/homebrew/bin/python3 /usr/local/bin/python3 \
         /Library/Frameworks/Python.framework/Versions/3.*/bin/python3 \
         "$HOME"/anaconda3/bin/python3 "$HOME"/miniconda3/bin/python3 "$HOME"/miniforge3/bin/python3 \
         /opt/anaconda3/bin/python3 /opt/miniconda3/bin/python3 /opt/homebrew/anaconda3/bin/python3 \
         /opt/homebrew/Caskroom/miniconda/base/bin/python3 /opt/homebrew/Caskroom/miniforge/base/bin/python3; do
  [ -x "$c" ] && cands+=("$c")
done

PY=""
for c in "${cands[@]}"; do
  if ok "$c"; then PY="$c"; break; fi
done
if [ -z "$PY" ]; then
  echo
  echo "  Python 3.10 or newer was not found on this Mac."
  echo "  Install it from https://www.python.org/downloads/ and start this file again."
  echo
  exit 1
fi
"$PY" app/start_demo.py "$@"
