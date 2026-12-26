# Beat at 170 BPM

On Play+, open the Slicer for a resident sample. With SLICES selected, press the upper left key to analyse it. Listen on the pads before applying the cuts. Turn the encoder for sensitivity or use Sample Start to find another distinct result. The upper left key applies and returns to CUT. From CUT, press it once for SLICES and again for Beat. The lower left key or Back cancels. In Slicer, Shift + Back undoes the cut edit.

## Choosing the source

These examples use four beats per bar, 16-bit samples and frames rounded to the nearest integer. Beat needs the complete sample in memory and rejects a payload of 262,144 bytes or more. An eligible size alone does not guarantee that the channels are present.

| Sample | 44.1 kHz | 48 kHz |
| --- | --- | --- |
| 1 stereo bar | 249,036 B, eligible | 271,060 B, refused |
| 2 mono bars | 249,036 B, eligible | 271,058 B, refused |
| 2 stereo bars | 498,072 B, refused | 542,116 B, refused |

For example, one stereo bar at 44.1 kHz takes 31 analysis passes. Two mono bars take 61. These are counts of work units. Elapsed time depends on foreground scheduling.

Use a shorter source or manual slices for longer loops. Keep manual slicing on both original Play profiles. See [the detector comparison on RT and K66](jam-j35.en.md). This study leaves the interface, sample loader and project format unchanged.

## Engineering check

With the existing Python emulator environment, run these from the repository root. Set BUILD to a directory containing the patched Play+ and universal Play images and the Play+, RT and K66 link maps.

```sh
export PYTHONPATH="$PWD/cfw/vdev:$PWD/cfw/tests:$PWD/cfw/tools"
python3 cfw/tests/test_j34_beat.py "$BUILD"
python3 cfw/tests/test_j34_windows.py "$BUILD"
```

The first probe exercises the linked Slicer with calibration impulses and an injected channel table. It checks refusal at 65,536 stereo frames and 131,072 mono frames, a short partially resident sample, interrupted analyses, Apply and Undo. The two Play profiles check manual edits and Undo.

The second probe bypasses the residency test in a separate experiment. It feeds the Play+ detector one preceding hop and up to eight new hops from synthetic planes. At 44.1 and 48 kHz the largest stereo payloads per pass were 9,216 and 10,044 bytes. A separate two-second trial at 192 kHz needed 13,392 bytes per stereo window with two new hops and one preceding hop. These counts exclude the detector, any transfer buffers and alignment. The detector state and the cut lists for all 16 thresholds matched a full scan for the six fixtures above and the three two-second stereo fixtures. A stack fill probe observed 124 bytes written from the top of the test stack including the call arguments. This is a lower bound for the isolated function. It excludes the panel, interrupts and any reader.

## Still open

A synchronous disk read can stall foreground work. A waveform and a full reported length for an untracked sample do not prove that both planes are resident. Stream heads cover triggered positions and cannot guarantee an arbitrary late pad attack. The window experiment supplies its own memory. It implements neither a stream nor pad audition.

Analysis and pad audition have independent residency checks. Review both together. Before raising the limit, prove ownership and lifetime of both planes or arrange a bounded nonblocking read. Cancel on rebinding, page exit and media changes. Check late attacks, simultaneous tracks, stack use under interrupt load, underruns, and the timing of Stop and restart on target hardware. Compare the sound at both edges by ear. No physical or listening result is claimed here.
