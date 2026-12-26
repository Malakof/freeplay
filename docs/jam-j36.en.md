# Testing high notes, sample edges and short grains

Use J37 on One Shot tracks to repeat a short resident region. J36 and J46 below describe laboratory checks.

## J36 · Streaming at high pitches

### C25 streaming

When several voices need the same chunk of the same sample in the same direction, C25 reads it once. Each voice keeps its own ring buffer. The most urgent voice receives the data first. Equal deadlines rotate after a successful read. Both C24 and C25 can request up to two 4,096-frame chunks per foreground tick. This change needs no new control or project field.

The [comparison](../cfw/tests/test_j36_pump.py) measures 20 blocks after priming, with eight voices and one foreground tick per block. Each block requests 128 positions per voice at 44.1 kHz. The table counts unavailable positions out of 20,480, before interpolation. Notes 108 and 119 are 48 and 59 semitones above the reference pitch. Each cell compares C24 → C25. Forward and reverse give the same totals on all three mono profiles. The aligned Play+ stereo case agrees.

| Eight voices | Missing at 108 | Missing at 119 | Reads at 108 | Reads at 119 |
|---|---:|---:|---:|---:|
| One sample, aligned | 3,328 → 0 | 11,256 → 0 | 70 → 14 | 70 → 22 |
| Four files, one aligned pair each | 3,328 → 0 | 11,256 → 6,384 | 70 → 54 | 70 → 54 |
| Eight separate files | 3,328 → 3,328 | 11,256 → 11,256 | 70 → 70 | 70 → 70 |
| One sample, staggered by 4,359 frames | 3,328 → 3,328 | 11,256 → 11,256 | 70 → 70 | 70 → 70 |

Reads include priming. For aligned voices, the count falls from 32 to 4 during priming and from 38 to 10 or 18 during playback. Pairs only save reads during priming, from 32 to 16. With separate files or staggered positions, the worst voice loses 512 instead of 768 positions at note 108 and 1,473 instead of 1,881 at note 119. With one tick **per voice** per block, both versions supply all requested positions.

**Longer Play+ check.** With `--extended`, 120 blocks, one tick per block and a start near the middle of the file, the test requests 122,880 positions per eight-voice run. At notes 108 and 119 the aligned group drops from 54,528 and 86,456 unavailable positions to zero in both mono and stereo. Four mono pairs drop to zero and 54,384 respectively. At note 108 these pairs need all 8,192 frames available per tick, leaving no margin for a delay. Independent and staggered streams keep the C24 totals. Their worst voice improves from 13,568 to 6,912 unavailable positions at 108 and from 14,681 to 10,873 at 119. Both directions agree on unavailable positions and reads. The firmware miss counter can differ by direction because it includes neighbouring frames. This run covers about 0.35 seconds of nominal output.

The [foreground cost test](../cfw/tests/test_j36_cost.py) holds the readers still and fills eight aligned Play+ rings with 8,192 frames each. For this amount of work C24 takes eight ticks and 16 reads. C25 takes one tick and two reads. Emulated ARM instruction counts fall from 1,113,572 to 86,421 in mono and from 1,572,324 to 225,581 in stereo. The work is more concentrated in stereo. The first tick rises from 196,595 to 225,581 instructions, about 15% more.

The copy loop also matters when no read can be shared. C25 copies contiguous mono frames in runs, using aligned 64-byte copies where possible. With eight staggered Play+ mono voices, both versions use 16 reads, but the total falls from 1,113,572 to 148,336 instructions. For stereo, C25 separates the channels once per read. The first tick falls from 189,943 to 83,873 instructions for a single voice and from 196,595 to 91,031 for eight staggered voices.

These are short synthetic runs with a memory-backed disk and zero simulated card latency. Missing positions do not measure audible silence. Instruction counts do not measure time on the device. Long runs, variable card delays, listening and peak load on the instrument remain open. See [how to reproduce the comparison](DEVELOPING.md#reproduce-the-c25-checks).

### Earlier single-read experiment

The original study assumed one 4,096-frame chunk per pass on all three profiles. The three original tests in this study use synthetic mono data and ARM calls. For an ideal sustained transfer after the initial lead runs out, the interval between pump passes must average no more than the following values in milliseconds. This calculation assumes a 44.1 kHz source at unity speed on note 60, identical pitches and no other work.

| Note | One voice | Two voices | Eight voices |
| --- | ---: | ---: | ---: |
| 105 | 6.9033 | 3.4517 | 0.8629 |
| 108 | 5.8050 | 2.9025 | 0.7256 |
| 109 | 5.4792 | 2.7396 | 0.6849 |
| 114 | 4.1047 | 2.0524 | 0.5131 |
| 119 | 3.0751 | 1.5375 | 0.3844 |

The pump probe starts with four chunks per voice and exercises 20 blocks of 128 nominal reader positions, in both directions. The in-memory disk returns a nonzero position-coded signal with zero simulated service time. At note 119 with eight voices and one foreground pass per audio block, 13,696 of 20,480 positions were unavailable. This total includes the initial lead. It does not estimate long-run loss. At one pass per voice per block all positions were available. The test drives a schedule explicitly. Physical throughput and real audio timing remain unknown.

The separate IRQ probe supplies a ready 2,048-frame head beginning 64 frames before a late Start. At note 119 with an empty ring, 62 of 128 nominal forward positions were missing. In the artificial reverse experiment the block starts at the same offset within its own head, 64 frames after the head begins, and reads backwards. The forward fixture starts at frame 132,608 and the reverse one at 129,536. The forward head does not cover the lower end of that span. All 128 positions were missing. Real reverse playback starts from the other end of the region. This separate probe distinguishes the head from the ring by constant values. It checks which source the reader receives before interpolation. The position-coded pump test checks individual frame addresses modulo 32,749. At note 109 the head example loses ten forward positions. An additional one lacks the following frame for interpolation. These figures do not measure rendered silence. The firmware miss counter counts missing source locations and can include neighbouring frames. It cannot be used directly as an output-frame counter.

## J37 · Resident sample boundaries

On a One Shot sample track, open **Start / End**. Hold Shift, tap the top key to latch **ENGINE**, then tap the bottom key while still holding Shift. **Loop: short forward** arms that track. Repeat the gesture for **Loop Off**. Back leaves ENGINE. Switching to Slice turns Loop off. The LOOP badge shows the track setting. A reverse region still shows REV.

Set the loop with the normal Start and End controls for each trig. Use a short resident sample and a forward region. During playback each eligible trig repeats that region until another note takes the voice. A loop can continue across a pattern change. Stop and Loop Off prevent the next wrap. The current pass can still finish if the instrument keeps sounding. The setting follows the project. Its track mask uses a marker and complement in retired FreePlay settings bytes. Older files without that marker and factory projects default to off. The trig positions, cut list and step format stay unchanged.

The sample must occupy less than 256 KiB as 16-bit PCM. Playback speed must be between 0.5 and 2 source frames per output frame. Allow at least ten blocks of source audio (1,290 frames at normal speed). The loop uses the live sequencer voice while the streaming engine is available. It skips reversed regions, streaming samples, pad auditions, offline renders and pool operations. Each pass can finish up to one block early. The loop can drift against the beat. Offline exports omit the repeats. Each pass fades toward silence then back in over three blocks per edge. A voice that has not reached silence at the join ends normally. The first hit also fades in. Expect a level dip of about 20 ms at the join and the envelope to start again. Listen on hardware before relying on the result.

Run `cfw/tests/test_j37_loop.py BUILD` for the control and reader tests. The linked renderer uses synthetic input and a host-supplied gain table. It cannot verify the analogue output or real-time scheduling.

### Earlier envelope measurements

When the test returns a reader to its starting position, the playhead records a new start time. With Sustain at 100 and Release off, the last three envelope intervals reach approximately two thirds, one third and zero at block-aligned positions in both directions. At frame 1,000 forward the gain is one third. At frame 24 reverse the gain is already zero. With Sustain off and Release at 50, the last four in this eight-interval region reach three quarters, half, one quarter and zero. Release depends on the region length. The probe writes the positions and initial gain, then calls the linked envelope. These results do not prove a continuous loop. A repeated attack, the reader's level ramp and the phase of a real seam still need separate tests.

## J46 · One resident grain

The laboratory example repeats one 1,024-frame region on one simulated reader. A host-side 64-frame taper limits the two ends of an intentionally mismatched seam to zero. The other reader remains idle. The taper is outside the firmware. The test exercises the envelope only. It never schedules a second reader or a stream. There is no overlap, extra playback voice or persisted grain mode. The test gives no interrupt budget or evidence about perceived sound.

## Reproduction and limits

Use the existing emulator environment with the Play+ and universal Play builds and all three link maps. Set BUILD to the directory containing both profile folders. Run from the repository root.

```sh
export PYTHONPATH="$PWD/cfw/vdev:$PWD/cfw/tests:$PWD/cfw/tools"
python3 cfw/tests/test_j36_stream.py "$BUILD"
python3 cfw/tests/test_j36_pump.py "$BUILD"
python3 cfw/tests/test_j37_edges.py "$BUILD"
python3 cfw/tests/test_j37_loop.py "$BUILD"
```

Record forward and reverse high-note playback on multiple cards per model. Compare a resident render to the same streamed source, recording the longest silent gap, reader position and actual transfer latency. Measure peak audio time and overruns on each CPU under full load. For loops and grains, check the active neighbour tracks, attack, release, cancellation, project recall, level matching and seam audibility on the device.
