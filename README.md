# rattle-dragster

5.57 is the fastest time Dragster (Activision, Atari 2600, 1980) can show. This is a machine-checked proof of that, for the actual 2048 bytes on the NTSC cartridge, written in [Rattle](https://github.com/anthropics/rattle).

    pictures: 1614
    instructions: 6738479
    bytes from the rest of the console: 48523
    player: 1
    5.57 is the lowest time that this cartridge can show: proved

The answer isn't new. The old 5.51 record has been argued over for years, and several searches and models already landed on 5.57 (credits below). What I wanted was the version with no "trust my model of the game" step in it. As far as I can find, this is the first one that's finished.

## What's proved

`Lowest rom = Bound rom × Met rom`, in [specs/Bound.antt](specs/Bound.antt). That is, two things:

- **Nothing beats it.** Start the processor with any junk in RAM and registers, let the joysticks, switches, timer and video chip return any bytes they like, and run for as long as you want. At the top of the game's main loop, a car that is over the line and not disqualified shows either blanks or 5.5778 and up (the screen drops the last two digits).
- **5.57 happens.** There is a run from power-on that gets there. The inputs are in [tools/557.inputs](tools/557.inputs).

How it gets there:

1. `cpu/` is a 6507 whose code is proved to match a readable spec, every bus access included.
2. `src/lift.rt` and `src/play.rt` check that the cartridge's code does what `specs/Frame.antt` says the game does. 40 blocks of code, 22.6 million cases.
3. `src/search.rt` searches the car's rules from all 512 possible starts. The fewest turns to the finish is 167, and 167 x 0.0334 = 5.5778.
4. `src/met.rt` plays the 5.57 run on the 6507.

The checkers are themselves proved, so a "yes" from them is a theorem about the bytes you fed in. No axioms and no holes.

### Can player inputs make the game execute code from RAM?

No. This rules out arbitrary code execution (ACE) by injecting instructions into RAM. After **any number of instructions** from power-on, including during startup and between pictures, the program counter is at one of 778 instruction starts in ROM. At each of the three return instructions, the next address must follow a call to that routine. This is [`Flow`](specs/Bound.antt), part of `Bound`. The same checker proves it and the time limit together.

You can check the address list by starting at the reset vector, following both paths of every branch, taking direct jumps, following both the call and its continuation, and stopping at returns. Each bit of `starts_word` marks one address from `$F000` up, low bit first. The proof checks membership in that fixed list. It doesn't prove that every listed address is reachable or that a return always matches the most recent call.

## Can anything cheat it?

No, and each way I could think of has its own lemma. They all feed into `game-half` in [proofs/Bound.antt](proofs/Bound.antt), so this is one theorem and not a checklist.

| Route | Why it doesn't help | Lemma |
| --- | --- | --- |
| Odd state when the clock starts | All 512 starts are searched | `ahead-start` |
| Shifting or moving during the countdown | The car stays put, and shifting early disqualifies it | `waited` |
| Clock starts late or not at zero | The countdown zeroes both clocks | `fair-started` |
| Clock counts slow or rolls over | Always 0.0334 a turn, and a full clock stops the car short of the line | `ticks-next`, `raced` |
| Clock stops early | A stopped car never moves again, so it can't cross later on an old time | `parked` |
| Reset or stick right mid-race | Distance is cleared, new countdown | `held-reset` |
| Select, held or tapped | Both cars off, clocks blank | `held-chosen`, `selected-shape` |
| The other player's inputs | Each car only takes its own turns, and the proof allows any inputs on both | `kept-frame` |
| Game 2 steering, scraping the wall | The search already allows any gas pattern | `steered-shape` |
| Blowing the engine at the line | Disqualified, and it stays that way | `turn-blown`, `drove-out` |
| The game falling asleep mid-race | No car moves until Reset or Select | `fair-asleep`, `held-played-one` |
| The random byte hitting 0, which would turn Reset into Select | It never does | `shuffled-byte` |
| Leftover memory at power-on | The proof starts from any RAM | `Boots` in [specs/Bound.antt](specs/Bound.antt) |

Is the 5.57 run itself fair? I'd say yes. It's player 1 in game 1, no disqualification, using the gas button, stick left and two presses of Reset before the race that counts. (The file also has player 2 driving and the colour switch flipping a lot. Neither matters, the replay gets to 5.57 without either.) It is timed to the frame though, so good luck.

## How few presses does 5.57 take?

**One gas press and nine pulls left.** Start with both controls up. Count presses during the countdown and exclude Reset. In game 1, player 2 holds left before the light, presses gas three turns early and lets go of the stick on turn 0. Tap left on turns 10, 30, 55, 86, 95, 108 and 117. Pull left on 144, hold it through the line and release gas on 145.

After [building](#running-it), replay the [ten-press run](tools/buttons.awk) with the proved checker and run the separate [input search](tools/buttons.cpp).

    awk -f tools/buttons.awk > buttons.inputs
    tools/lowest.sh ROM "$(bazel info bazel-bin)/dragster" buttons.inputs
    c++ -O3 -std=c++17 tools/buttons.cpp -o /tmp/buttons && /tmp/buttons

The checker proves the finish. The game 1 minimum comes from an exhaustive C++ search over all 512 starts in [the rules](specs/Rules.antt). Eight pulls with unlimited gas reach at most 24,803, **29 short**. Never releasing gas, even with a delayed press or no press, reaches at most 24,010. Nine pulls need eight releases, so the run also minimizes contact changes at 19.

How soon can you stop changing inputs on other 5.57 runs? In the model, you can leave both controls up for the last 15 turns or hold a fixed combination for 33. One turn longer fails in either case. These input bounds are computational results without Rattle proofs.

## What you still have to trust

- **The 6507 spec is the real chip.** Tested, not proved: all 1,510,000 [SingleStepTests](https://github.com/SingleStepTests/65x02) vectors for the 151 documented opcodes pass. An undocumented opcode stops the model, and the proof shows the game never reaches one.
- **The wiring.** 13 address pins and no interrupts. A12 high reads the 2048-byte ROM, and writes there do nothing. A12 low, A9 low and A7 high is the 128 bytes of RAM, which gives back the byte last written and which nothing else changes. The processor starts at the reset vector, with anything in RAM, registers and flags.
- **Nothing about the rest.** Video chip, timer and ports can return anything, writes to them do nothing the processor can see, and time is counted in instructions. So no timing is assumed, including the line that halts the processor until the end of a scan line.
- **What the screen draws.** The proof is about bytes in RAM at the top of the main loop: the clock, the distance and the disqualified flag. That the picture shows the time from those clock bytes, a word in its place for a disqualified car and blanks for `$AA` is something I read off the code, not something proved.
- **The code that reads your ROM file** and prints the answer (`src/main.rt`, `src/check.rt`, `tools/lowest.sh`, about 250 lines). It is proved safe, not correct. What you trust is that it hands your file's 2048 bytes to `lowest` and prints "proved" only when that returns true.
- **Rattle.** It's an unaudited research preview, and I ran it with a third-party build of the compiler, not one I built from source.

Also, the 5.57 run is a run on the model, where the timer and the video chip always read 0. It has not been played back on a real console.

## What if RAM fails?

One flipped or stuck RAM bit can leave a car over the line with 5.51 on the clock and no disqualification. [Three checked examples](BITFLIPS.md) show how. This is a separate result about a faulty console and says nothing about the disputed record.

## Running it

You need x86-64 Linux with AVX2 (an emulated container on an Apple Silicon Mac works, that's what I used), Bazel 9.3.1, and Rattle at commit `3237c1496bb7566637d2bacf51c67d8c984d4e56` checked out next to this repo as `../rattle`, with its compiler at `../rattle/rattle/build/rattle`.

    bazel build //...

That checks every proof. Then check the cartridge (several minutes):

    tools/lowest.sh ROM "$(bazel info bazel-bin)/dragster"

The ROM isn't included, bring your own copy (NTSC, 2048 bytes, SHA-1 `944c52de85464070a946813b050518977750e939`).

To rerun the processor tests, clone SingleStepTests/65x02 and:

    cpu/tools/vectors.py PATH/TO/65x02/6502/v1 "$(bazel info bazel-bin)/cpu/tools/harness/harness"

If you only read one file, read `specs/Bound.antt`, then `specs/Frame.antt` and `specs/Atari.antt`. Everything in `proofs/` is for the checker.

## Credits

- [ratnes](https://github.com/mikolalysenko/ratnes) by Mikola Lysenko is where the idea came from, and parts of `cpu/` borrow from it (MIT, see [LICENSE](LICENSE)).
- Omnigamer, [esnard/dragster](https://github.com/esnard/dragster), [MrWint/dragster](https://github.com/MrWint/dragster) and [c0ntracode/dragster-breakdown](https://github.com/c0ntracode/dragster-breakdown) all got to 5.57 first.
- [finegeometer/coq-atari-emulator](https://github.com/finegeometer/coq-atari-emulator) stated the claim in Coq back in 2022 and left the proof open.
