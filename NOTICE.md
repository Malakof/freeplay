# Third-party parts

FreePlay's own code is under the MIT License (`LICENSE`). These parts come from others:

| Part | Where | Licence |
|---|---|---|
| Inter typeface (The Inter Project Authors) | `cfw/fonts/InterVariable.ttf`, built into `cfw/fonts/fonts.bin` and the firmware | SIL Open Font License 1.1, `cfw/fonts/LICENSE.txt` |
| Reverb written from Mutable Instruments' Elements reverb (Emilie Gillet) | `cfw/src/reverb.c` | MIT, `cfw/licenses/Elements-LICENSE.txt` |
| Filter topology as in Mutable Instruments' stmlib SVF (Emilie Gillet) | `cfw/src/svf.c` | MIT, `cfw/licenses/Elements-LICENSE.txt` (same author and licence) |
| Beat detection adapted from [play-envyu](https://github.com/envyuu/play-envyu/blob/f82b95f/fw/slview.c#L306-L402) (2026 play-envyu contributors) | `cfw/src/beat.c`, `cfw/src/beat.h` | MIT, `cfw/licenses/play-envyu-LICENSE.txt` |
| Call & Response adapted from [play-envyu](https://github.com/envyuu/play-envyu/blob/f82b95f/fw/nis.c#L403-L416) (2026 play-envyu contributors) | `cfw/src/rnd.c` | MIT, `cfw/licenses/play-envyu-LICENSE.txt` |
| Beat Accent, Loose Timing, Scale Walk, In Scale, Note Length and Octave Jump adapted from [play-envyu Randomize](https://github.com/envyuu/play-envyu/blob/f82b95f/fw/nis.c) (2026 play-envyu contributors) | `cfw/src/rnd.c` | MIT, `cfw/licenses/play-envyu-LICENSE.txt` |
| Track selection and trigger feedback adapted from [play-envyu Perform](https://github.com/envyuu/play-envyu/blob/f82b95f/fw/pf.c) (2026 play-envyu contributors) | `cfw/src/jam.c` | MIT, `cfw/licenses/play-envyu-LICENSE.txt` |
| Perform presets and loop lengths adapted from [play-envyu effects](https://github.com/envyuu/play-envyu/blob/f82b95f/fw/fx.c) (2026 play-envyu contributors) | `cfw/src/jam.c`, `cfw/src/jam_loop.c` | MIT, `cfw/licenses/play-envyu-LICENSE.txt` |
| Arpeggio patterns adapted from [play-envyu](https://github.com/envyuu/play-envyu/blob/f82b95f/fw/arp.c#L206-L219) (2026 play-envyu contributors) | `cfw/src/midifx.c` | MIT, `cfw/licenses/play-envyu-LICENSE.txt` |
| Per-step arpeggios adapted from [play-envyu](https://github.com/envyuu/play-envyu/blob/f82b95f/fw/arp.c) (2026 play-envyu contributors) | `cfw/src/jam_chord.c` | MIT, `cfw/licenses/play-envyu-LICENSE.txt` |
| Oct PingPong and Swell adapted from [play-envyu Echo](https://github.com/envyuu/play-envyu/blob/f82b95f/fw/fx.c) (2026 play-envyu contributors) | `cfw/src/midifx.c` | MIT, `cfw/licenses/play-envyu-LICENSE.txt` |
| Thin Out adapted from [play-envyu Randomize](https://github.com/envyuu/play-envyu/blob/f82b95f/fw/nis.c#L629-L639) (2026 play-envyu contributors) | `cfw/src/thin.c` | MIT, `cfw/licenses/play-envyu-LICENSE.txt` |
| Swap Steps and Scatter Steps adapted from [play-envyu Randomize](https://github.com/envyuu/play-envyu/blob/f82b95f/fw/nis.c#L578-L628) and its [step preview](https://github.com/envyuu/play-envyu/blob/f82b95f/fw/pf.c#L119-L141) (2026 play-envyu contributors) | `cfw/src/thin.c` | MIT, `cfw/licenses/play-envyu-LICENSE.txt` |
| In Scale+ adapted from [play-envyu Randomize](https://github.com/envyuu/play-envyu/blob/f82b95f/fw/nis.c#L466-L487) (2026 play-envyu contributors) | `cfw/src/rnd.c` | MIT, `cfw/licenses/play-envyu-LICENSE.txt` |
| Ideas from play-envyu (envyuu), used with the author's permission | `cfw/src/midifx.c`, `cfw/src/usbaudio.c` | MIT |

Include `cfw/licenses/play-envyu-LICENSE.txt` with any distribution of the Beat, Randomize, Echo or ARP adaptations.

The upstream installer saves `Inter-LICENSE.txt` and `Elements-LICENSE.txt` next to the firmware file.

The patch packages in `patches/` also carry compressed copies of the official firmware's boot logo and fonts. Their
place in flash holds FreePlay's code, and FreePlay draws them from the copies.
