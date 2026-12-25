#!/bin/sh
# Usage: blender/run.sh SCRIPT [--fast]     e.g. blender/run.sh train
cd "$(dirname "$0")/.." || exit 1
script=$1; shift
exec flatpak run org.blender.Blender --background --factory-startup --python-exit-code 1 --python "$PWD/blender/$script.py" -- "$@" 2>&1 |
  grep --line-buffered -vE '^(INFO|[0-9:]+ \| INFO)|^Fra:|cycles +\| WARNING (CUEW|HIPEW)|^$'
