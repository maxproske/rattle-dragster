#!/usr/bin/env bash
# What a fault could make your own dump of the cartridge show (BITFLIPS.md): asks the proved
# `flipped` or `stuck` of src/fault.rt whether the run of tools/557.inputs, the one that
# shows 5.57, shows 5.51 with one bit of RAM turned over once, or with one bit of RAM stuck.
# BYTE is the address of a byte of RAM in hex, 80 to FF, and BIT is 0 to 7.
#   tools/fault.sh ROM BINARY flip BYTE BIT PICTURE [INPUTS]   the bit is turned over at the top of that picture
#   tools/fault.sh ROM BINARY stuck BYTE BIT VALUE [INPUTS]    the bit is VALUE (0 or 1) from power-on
# Run on x86-64 Linux, with the binary that `bazel build //:dragster` made.
set -euo pipefail
rom=$1 binary=$2 kind=$3 byte=$((0x$4 - 0x80)) bit=$5 last=$6 inputs=${7:-$(dirname "$0")/557.inputs}
case $kind in
    flip) fault="0 $byte $bit 0 $((last / 256)) $((last % 256))" ;;
    stuck) fault="1 $byte $bit $last 0 0" ;;
    *) echo "the fault is flip or stuck" >&2; exit 2 ;;
esac
{
    echo "$fault"
    od -An -v -tu1 "$rom"
    for hex in $(grep -o '\b[0-9A-Fa-f][0-9A-Fa-f]\b' "$inputs"); do printf '%d ' "0x$hex"; done
} | "$binary" fault
