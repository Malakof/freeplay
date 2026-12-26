# J18 · Firmware headroom

> Historical reference. See [C23 results](jam-campagne.en.md#c23), the [current feature list](jam-roadmap.en.md#beta-progress) and the [Play+ test procedure](jam-c23-install.en.md).

> These results and proposals refer to J18. See [J19 MIDI fixes, measurements and tests](jam-j19.en.md).

[Audio workload](jam-performance.en.md) · [Functional tests](jam-tests.en.md)

**Start with the Jam menu on all three profiles, then the display code on Play.** Combined with font compression, these three experiments free 614 bytes on Play+ and 2,515 on each Play board. All Play+ savings are in the font area. Auto Name still has 261 bytes free.

These are experimental builds. None of the changes shipped in J18 or ran on a physical device. An isolated build of `f1f97d3d` using Apple Clang 17, `CFW_RELEASE=1` and `-fstack-usage` reproduced all three `.map` files and both reference images byte for byte. The SHA-256 prefixes are `7fab5b706531` for Play+ 1.3.0 and `372a67ed393f` for universal Play 1.6.0.

## Initial free space in bytes

| Profile | Appended block | Main cave | Auto Name | Logos | Fonts, total | Largest gap in fonts |
|---|---:|---:|---:|---:|---:|---:|
| Play+ | 7,756 | 3,599 | 261 | 1,331 | 151,352 | 92,232 |
| Play RT | 6,200 | 2,912 | 3,199 | 4,378 | 132,114 | 92,232 |
| Play K66 | 9,588 | — | 1,177 | 1,581 | 85,142 | 68,528 |

The [linker](../cfw/tools/link.py) must fit each section into a single gap. The three `jam*.c` files account for 9,582, 10,012 and 10,018 bytes of `.text` in the font area respectively. K66 places the main code in its appended block.

## Measured savings after linking

| Isolated experiment, bytes | Play+ | RT | K66 |
|---|---:|---:|---:|
| Constant table for the [Jam menu](../cfw/src/jam.c) | 196 | 232 | 228 |
| `-fomit-frame-pointer` restricted to `DRAW_FILES` in [build.py](../cfw/tools/build.py) | 0 | 1,864 | 1,867 |
| Stock fonts and Inter, raw DEFLATE with `wbits=-10` | 422 | 416 | 411 |
| **All three combined and relinked** | **614** | **2,515** | **2,515** |

| Profile | Smaller `.text` | Of which Thumb | Smaller `.rodata` | Alignment savings | Appended block | Auto Name | Logos | Fonts |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Play+ | 380 | 284 | 226 | +8 | 0 | 0 | 0 | 614 |
| RT | 2,298 | 2,206 | 226 | −9 | 608 | 0 | 1,136 | 771 |
| K66 | 2,366 | 2,282 | 226 | −77 | 896 | 244 | 224 | 1,151 |

ELF markers `$t` and `$d` distinguish instructions from constants within `.text`. The last four columns show where the net savings land. The main cave is unchanged. The `.ppf` size stays the same on Play+ and drops by 4,230 bytes of HEX text on universal Play.

**If Auto Name becomes a priority on Play+**, moving `pipes.c` frees 3,470 bytes in Auto Name and uses 3,471 bytes in the font area. Code size stays the same.

## Checks and limitations

- **Menu.** A loop reads 17 entries of 12 bytes holding a label, choices, field offset computed with `offsetof`, and maximum. The table adds 188 net bytes of flash data. The simulated constructor receives the same arguments and callbacks with 17 allocations of 96 bytes. Stack usage at constructor entry drops from 96 / 104 / 104 to 64 bytes. Opening the menu drops from 665 to 438 instructions on Play+, 726 to 457 on RT and 729 to 458 on K66.
- **Display.** Play+ already omits the frame pointer. On each Play, 30 filter curves, 256 note names and 20 durations produced the same points and text with 5,820 fewer instructions overall. Check crash stack unwinding before adoption.
- **Fonts.** With zlib 1.2.12, the six streams shrink from 45,856 to 45,442 bytes. The [firmware decoder](../cfw/src/inflate.c) reproduced every byte on all three profiles with about 3.8% fewer instructions. The longest observed back-reference reached 762 bytes against a 768-byte limit. Recheck every stream with this decoder on each build.
- **Audio and RAM.** On each profile, 49 calls to `cfw_jam_audio` produced the same 156 simulated messages and identical 4,072-byte Jam state at each step. Instruction counts were unchanged on Play+ and fell by one per call on both Play boards. Stack frames for `cfw_jam_audio`, `cfw_pulse_input` and `cfw_inflate` remain 56, 144 and 2,280 bytes. Individual frames do not establish peak stack usage.

The combined build passed the standard checks, including 7/7, 7/7 and 9/9 built-in emulation tests. The targeted probes count Unicorn 2.1.4 `UC_HOOK_CODE` callbacks with simulated outputs. Hardware cycles, cache effects and timing remain unmeasured.
