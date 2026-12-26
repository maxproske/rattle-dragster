# Can one bad RAM bit give 5.51?

Yes. On the same NTSC cartridge, a single flip during play or a single bit stuck from power-on can leave a car over the line, stopped and eligible, with 05 51 in the first two clock bytes.

[Flipped and Stuck](specs/Faults.antt) are separate existence proofs. Each changes one assumption of [Bound](specs/Bound.antt), which requires RAM to keep the last value written. They say nothing about the likelihood of a fault, the pixels on a TV, or what happened in 1982.

## Check the three examples

After the [normal build](README.md#running-it), set `ROM` to your cartridge dump. Each command should end in `proved`.

    bin="$(bazel info bazel-bin)/dragster"
    tools/fault.sh "$ROM" "$bin" flip BA 1 1400
    tools/fault.sh "$ROM" "$bin" stuck B7 2 0
    awk 'NR == 1610 { $1 = "FF" } NR <= 1618' tools/557.inputs > 561.inputs
    tools/fault.sh "$ROM" "$bin" flip B5 4 1408 561.inputs

- **Distance.** Flipping bit 1 of $BA at picture 1400 puts the car two whole units ahead. It finishes in 165 turns instead of 167. The clock counts normally to 5.5110.
- **Clock rate.** Hold bit 2 of $B7 low from power-on. The same driving takes 167 turns, but the hidden clock byte loses precision and the clock ends at 5.5110.
- **Clock digits.** The one-line edit omits the last shift, making a 168-turn run worth 5.61. Clearing bit 4 of $B5 at picture 1408 takes a tenth off the clock.

The [driver](src/witness.rt) supplies the bit, timing and inputs. The [proved checkers](src/fault.rt) replay the processor and verify the result. The theorem statements quantify over the witnesses. The explanations above describe these particular runs.
