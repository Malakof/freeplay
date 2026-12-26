# Testing high notes, sample edges and short grains

These are laboratory checks for J36, J37 and J46. They leave the reader, audio output, controls and saved project unchanged.

## J36 · Streaming at high pitches

On all three profiles the pump can service one 4,096-frame chunk per pass. The three original tests in this study use synthetic mono data and ARM calls. For an ideal sustained transfer after the initial lead runs out, the interval between pump passes must average no more than the following values in milliseconds. This calculation assumes a 44.1 kHz source at unity speed on note 60, identical pitches and no other work.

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
```

Record forward and reverse high-note playback on multiple cards per model. Compare a resident render to the same streamed source, recording the longest silent gap, reader position and actual transfer latency. Measure peak audio time and overruns on each CPU under full load. Before enabling loops or grains, check the active neighbour tracks, attack, release, cancellation, project recall, level matching and seam audibility on the device.
