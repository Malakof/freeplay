# FreePlay Jam · credits and licences

This fork of [sloppyjoo/freeplay 1.0.2](https://github.com/sloppyjoo/freeplay/tree/217be18) adds Beat and the FreePlay Jam performance tools. The FreePlay authors' [MIT notice](LICENSE) is preserved. Original additions in this fork use the same licence. The exceptions below apply to the materials they identify. Polyend does not endorse this project.

## Original data exception and trademarks

Exception: cfw/presets/cc_presets.csv and cfw/src/ccpresets.h contain CC numbers
from MIDI Guide (https://github.com/pencilresearch/midi) by Pencil Research and
its contributors. They are shared under CC BY-SA 4.0:
https://creativecommons.org/licenses/by-sa/4.0/

Polyend, Play and Play+ are trademarks of Polyend. Their firmware is not part of
this project.

## Component inventory

The table lists the source and scope of each third-party component.

| Part | Where | Licence |
|---|---|---|
| Inter typeface (The Inter Project Authors) | `cfw/fonts/InterVariable.ttf`, built into `cfw/fonts/fonts.bin` and the firmware | SIL Open Font License 1.1, `cfw/fonts/LICENSE.txt` |
| Reverb written from Mutable Instruments' Elements reverb (Emilie Gillet) | `cfw/src/reverb.c` | MIT, `cfw/licenses/Elements-LICENSE.txt` |
| Filter topology as in Mutable Instruments' stmlib SVF (Emilie Gillet) | `cfw/src/svf.c` | MIT, [stmlib filter notice](cfw/licenses/stmlib-LICENSE.txt) |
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
| Hybrid SD streaming approach credited by upstream to [Tracker CE](https://github.com/polyend/tracker-ce/tree/24e7d401c815c6336936ddaae8dbd4f7a5e30388) | `cfw/src/stream.c`, `cfw/src/slice.h` | [Tracker CE terms](cfw/licenses/Tracker-CE-LICENSE.txt), part 1 for individual source modules. The integrated Tracker application and proprietary plug-ins are separate. |
| MIDI Guide by Pencil Research and contributors | [43 presets](cfw/presets/cc_presets.csv) selected and arranged in eight slots, packed by `gen_cc_presets.py` into `cfw/src/ccpresets.h` | [CC BY-SA 4.0](cfw/licenses/CC-BY-SA-4.0.txt) for the adapted data |
| DS kit tool | `cfw/tools/ds_kit.py` compiles the user's local play-envyu DS sources | The generated archive includes the source checkout's LICENSE and NOTICE_DS.md under Credits. |
| Inter webfont | `site/fonts/inter.woff2` | [SIL OFL 1.1](site/fonts/OFL.txt) |
| three.js by the three.js authors | `site/vendor/three.min.js` | [MIT](site/vendor/three.LICENSE) |
| Play model by sloppyjoo | `site/model/play.glb` | From upstream FreePlay, credited on the site |

## Distribution

Keep the FreePlay licence, this notice and the applicable third-party notices together. For a local firmware kit include `cfw/fonts/LICENSE.txt` and the files under `cfw/licenses/`. For a copy of the site retain its font and three.js notices. The [play-envyu licence](cfw/licenses/play-envyu-LICENSE.txt) also covers the ported Beat, Perform, Randomize, Echo and ARP code.

Jam source archives omit `patches/`. The historical upstream packages under `patches/` in Git include compressed boot logo and font data from the official device, as documented upstream. This repository grants no rights over Polyend firmware, factory sounds or trademarks. Supply your own official firmware locally. Keep generated firmware, kit archives, virtual SD cards, projects and samples out of Git.
