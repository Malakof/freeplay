# J11 · Jam options and audio load

[Français](jam-j11.fr.md) · [Roadmap](jam-roadmap.en.md)

Open **Menu → Jam**. Click a row, turn the encoder and click again. Settings last for the session and return to defaults at startup.

- **Perform FX → Creative** keeps MIDI Echo, CC Motion and Loop. **Classic** returns those three pad groups to Polyend effects. Release the pads before switching. Leaving Perform cancels the active scene.
- **Keep Selection → On** carries whole tracks between the grid and Perform. **Off** leaves selection to the original firmware.
- **Audio CPU → On** replaces the pattern number in the header with the average fraction of the audio processing budget used. It reads engine counters over roughly one second, with 128 samples per block. At 50% the engine used about 1.45 ms out of 2.90 ms. Two dashes indicate an unavailable reading. The display defaults to off.

This meter excludes individual peaks and display or card activity outside audio processing. Even a low average can hide a dropout. Emulator timing is artificial. The test injects a known average to check the calculation.

## Where are the LFOs?

The general **Menu → LFO / Matrix** assigns four LFOs to the eight sample tracks. On Play+, open **PATCH** on a synth track. VAP and WTFM have two LFOs under SHAPE and their own matrix on the bottom key. FAT and ACD have engine-specific MOD pages, DIRT uses SHAPE. Those settings belong to the patch. For external synths see [CC Motion](jam-j8.en.md).

The envyu palettes increase LED distinction for red/green or blue/yellow colour vision differences. [Norns](https://github.com/envyuu/play-envyu/tree/f82b95f/fw/norns) mode turns the grid and knobs into a controller for a separate monome norns. Both remain proposals.
