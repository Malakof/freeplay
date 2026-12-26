# J31 · Audition a slice before Play

[Français](jam-j31.fr.md) · [Guide](../README.md) · [Shuffle](jam-j25.en.md) · [Progress in French](jam-campagne.fr.md)

**Prototype for Play+ 1.3.0 and Play 1.6.0 (RT and K66).** To audition a slice before the first **Play**, the sample must be fully loaded in RAM. The J19 beta and J24M kit still require playing the track once.

In a copy of a project, choose a two-second mono loop at 44.1 kHz. Make one step play it. Open **Sample Start / End**, hold **Shift** and press the upper left key. Select **Slice** with the encoder, release **Shift** and press **Back**.

[![Slice 4 before the first Play · Play+](https://cdn.jsdelivr.net/gh/Malakof/freeplay@d98a8414434f47ad3aa8808454d25f8486fa5458/screens/jam/slicer-cold.png)](../screens/jam/slicer-cold.png)

## Compare two attacks

Before starting the song, choose eight slices in **SLICES**. Alternate between two pads containing different attacks. The pads leave the pattern untouched. A cold voice starts from note 60 with the current voice settings. A voice that has already played that sample keeps its last pitch and level. An active voice playing another sample takes priority.

The reader accepts less than 256 KiB of 16-bit PCM at 8 to 192 kHz. The original Play loads samples in mono. On Play+, the two-second loop at 44.1 kHz exceeds this limit in stereo. Try one second in stereo or two in mono. If the sample streams from the card, the pad selects the slice without playing it, even after the track has played.

## Keep or discard

**Shift + lower left key** opens **PLACE**. **Back** closes the preview without editing any steps. Click the encoder to place the slices. To undo, leave the view with **Back** and press **Shift + Back** from home. To undo a cut edit, see [J32](jam-j32.en.md).

## Tests

The reader test `cfw/tests/slicer_audition.py` calls ARM firmware methods with a simulated gain table and test signals. It checks playback progress and compares the next note’s output. Listen on hardware to assess clicks, level and latency.

**Virtual testing only.** Early builds could leave the reader active after sample deletion. The prototype now stops pad audition before moving its sample data. Oversized files show **Short samples only**. Wait for the audition to finish before changing the pool. See the [validation notes in French](jam-campagne.fr.md#intégration-du-slicer).

Separate design and test notes in French · [J34](slices/j34.fr.md)
