#!/bin/sh
# Export the print files to stl/ and the fit-check bodies to build/, then check them.
# Needs: openscad, python3 with trimesh and manifold3d
set -eu
cd "$(dirname "$0")"
mkdir -p stl build
export1() { openscad -q -D "part=\"$1\"" -o "$2" lipotester_housing.scad; }
pids=
for p in base lid qs8_front qs8_rear oled_bar; do export1 $p stl/$p.stl & pids="$pids $!"; done
for p in a_base a_lid a_holder a_bars hw_base hw_qs8 hw_lid; do export1 $p build/$p.stl & pids="$pids $!"; done
for pid in $pids; do wait "$pid"; done
python3 check_fit.py
