#!/bin/bash
# Benchmark MuMax3 on a cloud VM. Prints JSON lines to bench.out.
set -e
cd ~/mm
if [ ! -x mumax3 ]; then
  curl -sL -o mm.tgz https://github.com/mumax/3/releases/download/v3.12/mumax3.12_linux_cuda12.9.tar.gz
  tar xzf mm.tgz
  EXE=$(find . -name mumax3 -type f | head -1)
  ln -sf "$EXE" mumax3
  # the tarball ships its CUDA libraries next to the binary
  echo "lib dir: $(dirname "$EXE")"
fi
export LD_LIBRARY_PATH="$(dirname "$(readlink -f mumax3)"):$LD_LIBRARY_PATH"
export MUMAX3_EXE="$PWD/mumax3"
python3 -c "import numpy" 2>/dev/null || { sudo apt-get update -qq; sudo DEBIAN_FRONTEND=noninteractive apt-get install -y -qq python3-numpy; }
nvidia-smi --query-gpu=name,driver_version --format=csv,noheader
# the scripts mm_asi.py, mm_exp.py and cmp.py must sit next to this file in ~/mm
for w in 1 1 1 2 4 8; do python3 mm_exp.py bench 4 $w; done
python3 cmp.py
