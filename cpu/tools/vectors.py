#!/usr/bin/env python3
"""Runs the SingleStepTests 65x02 vectors (the NMOS set, 6502/v1) through tools/harness.

    vectors.py PATH/TO/65x02/6502/v1 COMMAND...

With ONLY=69,e9 in the environment it runs just those opcodes' files.

With NARROW=1 it tests the 13 address pins: the harness gets an argument and runs
`step_6507`, and every address in a test's memory and bus cycles is cut to 13 bits here
(PC stays whole). A test is left out, and counted as such, if two of its addresses that
differ become the same, since its memory would then no longer be the vector's.

COMMAND runs the harness, reading standard input. The vectors (MIT, Thomas Harte et al,
https://github.com/SingleStepTests/65x02) aren't kept in this folder.

The harness gives the core all 16 address bits, as the vectors need. A test passes if
A, X, Y, S, PC, the six flags, every listed byte of memory, the number of cycles and each
cycle's address, byte and direction all match. Bits 4 and 5 of P are in no register of
the core, so they are compared only where they reach memory, in what PHP and BRK push.
"""
import json
import os
import subprocess
import sys

ADC = {0x69, 0x65, 0x75, 0x6D, 0x7D, 0x79, 0x61, 0x71}
SBC = {0xE9, 0xE5, 0xF5, 0xED, 0xFD, 0xF9, 0xE1, 0xF1}


NARROW = bool(os.environ.get("NARROW"))


def narrowed(test):
    """The test with 13-bit addresses, or None if two of its addresses collide."""
    seen = {}
    for addr in [a for key in ("initial", "final") for a, _ in test[key]["ram"]] + [c[0] for c in test["cycles"]]:
        if seen.setdefault(addr & 0x1FFF, addr) != addr:
            return None
    cut = lambda rows: [[row[0] & 0x1FFF] + row[1:] for row in rows]
    return {
        "name": test["name"],
        "initial": dict(test["initial"], ram=cut(test["initial"]["ram"])),
        "final": dict(test["final"], ram=cut(test["final"]["ram"])),
        "cycles": cut(test["cycles"]),
    }


def numbers(test):
    out = []
    for key in ("initial", "final"):
        s = test[key]
        out += [s["pc"], s["s"], s["a"], s["x"], s["y"], s["p"], len(s["ram"])]
        for addr, val in s["ram"]:
            out += [addr, val]
    out.append(len(test["cycles"]))
    for addr, val, kind in test["cycles"]:
        out += [addr, val, 1 if kind == "write" else 0]
    return " ".join(map(str, out))


def main():
    folder, command = sys.argv[1], sys.argv[2:]
    rows, totals, left_out = [], {}, 0
    if NARROW:
        command = command + ["13"]
    only = os.environ.get("ONLY")
    for opcode in ([int(o, 16) for o in only.split(",")] if only else range(256)):
        with open(f"{folder}/{opcode:02x}.json") as f:
            tests = json.load(f)
        if NARROW:
            whole = len(tests)
            tests = [t for t in map(narrowed, tests) if t]
            left_out += whole - len(tests)
        text = "\n".join(numbers(t) for t in tests) + "\n"
        verdicts = subprocess.run(command, input=text, capture_output=True, text=True, check=True).stdout.strip()
        if len(verdicts) != len(tests):
            sys.exit(f"{opcode:02x}: {len(tests)} tests but {len(verdicts)} verdicts")
        groups = {}
        for test, verdict in zip(tests, verdicts):
            name = f"{opcode:02x}"
            if opcode in ADC or opcode in SBC:
                name += " decimal" if test["initial"]["p"] & 8 else " binary"
            groups.setdefault(name, []).append((verdict, test["name"]))
        for name, results in groups.items():
            run = len(results)
            passed = sum(v == "P" for v, _ in results)
            skipped = sum(v == "U" for v, _ in results)
            failed = [(v, n) for v, n in results if v not in "PU"]
            rows.append((name, run, passed, skipped, len(failed)))
            kind = "ADC " + name[3:] if opcode in ADC else "SBC " + name[3:] if opcode in SBC else "other"
            if skipped == run:
                kind = "unsupported"
            t = totals.setdefault(kind, [0, 0, 0, 0])
            for i, n in enumerate((run, passed, skipped, len(failed))):
                t[i] += n
            print(f"{name:<12} run {run:>5}  passed {passed:>5}  unsupported {skipped:>5}  failed {len(failed):>5}"
                  + ("  first: " + " ".join(f"{v}:{n!r}" for v, n in failed[:3]) if failed else ""), flush=True)
    print()
    for kind, (run, passed, skipped, failed) in sorted(totals.items()):
        print(f"{kind:<12} run {run:>8}  passed {passed:>8}  unsupported {skipped:>8}  failed {failed:>8}")
    opcodes = {name[:2] for name, *_ in rows}
    supported = {name[:2] for name, run, passed, skipped, failed in rows if skipped == 0}
    print(f"opcodes: {len(opcodes)}, of which run {len(supported)}, unsupported {len(opcodes) - len(supported)}")
    if NARROW:
        print(f"left out, as their addresses collide in 13 bits: {left_out}")
    mixed = [name for name, run, passed, skipped, failed in rows if 0 < skipped < run]
    if mixed:
        print("partly unsupported:", mixed)


main()
