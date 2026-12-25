#!/usr/bin/env bash
# The whole theorem for your own dump of the cartridge (NTSC, 2048 bytes): asks the proved
# `lowest` of src/lowest.rt whether no play of these bytes shows less than 5.57 and whether
# this run shows 5.57. It takes some minutes. The dump isn't part of this project; the run is
# tools/557.inputs: the RAM at power-on, the registers A X Y S, then five bytes a picture
# (the stick port, the switches as read first and again, the two fire buttons), in hex.
# Run on x86-64 Linux, with the binary that `bazel build //:dragster` made:
#   tools/lowest.sh ROM BINARY [INPUTS]
set -euo pipefail
rom=$1 binary=$2 inputs=${3:-$(dirname "$0")/557.inputs}
{
    od -An -v -tu1 "$rom"
    for hex in $(grep -o '\b[0-9A-Fa-f][0-9A-Fa-f]\b' "$inputs"); do printf '%d ' "0x$hex"; done
} | "$binary"
