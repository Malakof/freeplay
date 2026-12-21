# Third-party parts

FreePlay's own code is under the MIT License (`LICENSE`). These parts come from others:

| Part | Where | Licence |
|---|---|---|
| Inter typeface (The Inter Project Authors) | `cfw/fonts/InterVariable.ttf`, built into `cfw/fonts/fonts.bin` and the firmware | SIL Open Font License 1.1, `cfw/fonts/LICENSE.txt` |
| Reverb written from Mutable Instruments' Elements reverb (Emilie Gillet) | `cfw/src/reverb.c` | MIT, `cfw/licenses/Elements-LICENSE.txt` |
| Filter topology as in Mutable Instruments' stmlib SVF (Emilie Gillet) | `cfw/src/svf.c` | MIT, `cfw/licenses/Elements-LICENSE.txt` (same author and licence) |
| Ideas from play-envyu (envyuu), used with the author's permission | `cfw/src/midifx.c`, `cfw/src/usbaudio.c` | MIT |

The installer saves `Inter-LICENSE.txt` and `Elements-LICENSE.txt` next to the firmware file.

The patch packages in `patches/` also carry compressed copies of the official firmware's boot logo and fonts. Their
place in flash holds FreePlay's code, and FreePlay draws them from the copies.
