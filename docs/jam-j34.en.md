# Beat at 170 BPM

On Play+, open the Slicer for a resident sample. With SLICES selected, press the upper left key to analyse it. Listen on the pads before applying the cuts. Turn the encoder for sensitivity or use Sample Start to find another distinct result. The upper left key applies and returns to CUT. From CUT, press it once for SLICES and again for Beat. The lower left key or Back cancels. In Slicer, Shift + Back undoes the cut edit.

## Two seconds of stereo on Play+

To keep one longer file in memory, stop playback and import a 16-bit stereo WAV directly from **Samples**. Begin its file name with `BeatRAM_`, for example `/Samples/BeatRAM_Break.wav`. From C24 onward, keep the filename within 121 bytes and the source path within 255 bytes. The browser may impose a shorter limit. Use fewer than 131,072 frames. A two-second loop uses 352,800 bytes at 44.1 kHz or 384,000 at 48 kHz. Leave that much sample memory free. This import requests the whole sample and can fail if it does not fit.

Only the latest qualifying import can use extended Beat. An insert, a deletion or a project reload ends that permission. Import again before making new cuts. Since C24, Jam reserves an extra 16 KiB for streaming on Play+. Some long paths that previously forced the entire sample into memory can now stream. Import an eligible loop with the prefix again if Beat needs it resident. The project never stores the permission. An ordinary file name, an oversized file or playback during import leaves the normal loader rules in place.

## Ordinary imports

These examples use four beats per bar, 16-bit samples and frames rounded to the nearest integer. Beat needs the complete sample in memory and rejects a payload of 262,144 bytes or more. An eligible size alone does not guarantee that the channels are present.

| Sample | 44.1 kHz | 48 kHz |
| --- | --- | --- |
| 1 stereo bar | 249,036 B, eligible | 271,060 B, refused |
| 2 mono bars | 249,036 B, eligible | 271,058 B, refused |
| 2 stereo bars | 498,072 B, refused | 542,116 B, refused |

For example, one stereo bar at 44.1 kHz takes 31 analysis passes. Two mono bars take 61. These are counts of work units. Elapsed time depends on foreground scheduling.

Use a shorter source or manual slices for longer loops. On original Play, use [Beat for short mono samples](jam-j35b.en.md) or manual slicing. See [the detector comparison on RT and K66](jam-j35.en.md). The table applies to ordinary imports.

## Engineering check

With the existing Python emulator environment, run these from the repository root. Set BUILD to a directory containing the patched Play+ and universal Play images and the Play+, RT and K66 link maps.

```sh
export PYTHONPATH="$PWD/cfw/vdev:$PWD/cfw/tests:$PWD/cfw/tools"
python3 cfw/tests/test_j34_beat.py "$BUILD"
python3 cfw/tests/test_j34_windows.py "$BUILD"
```

The first probe exercises the linked Slicer with calibration impulses and an injected channel table. It checks refusal at 65,536 stereo frames and 131,072 mono frames, a short partially resident sample, interrupted analyses, Apply and Undo. A simulated stock insert calls the linked header and loader hooks. Two seconds of stereo at both rates pass Apply and Undo. An edit during analysis cancels it even at the same PCM address. The two Play profiles check manual edits and Undo.

The second probe bypasses the residency test in a separate experiment. It feeds the Play+ detector one preceding hop and up to eight new hops from synthetic planes. At 44.1 and 48 kHz the largest stereo payloads per pass were 9,216 and 10,044 bytes. A separate two-second trial at 192 kHz needed 13,392 bytes per stereo window with two new hops and one preceding hop. These counts exclude the detector, any transfer buffers and alignment. The detector state and the cut lists for all 16 thresholds matched a full scan for the six fixtures above and the three two-second stereo fixtures. A stack fill probe observed 124 bytes written from the top of the test stack including the call arguments. This is a lower bound for the isolated function. It excludes the panel, interrupts and any reader.

## Still open

A synchronous disk read can stall foreground work. A waveform and a full reported length for an untracked sample do not prove that both planes are resident. Stream heads cover triggered positions and cannot guarantee an arbitrary late pad attack. The window experiment supplies its own memory. It implements neither a stream nor pad audition.

Analysis and pad audition have independent residency checks. Review both together. Extending this to arbitrary streamed files would require bounded nonblocking reads. Cancel on rebinding, page exit and media changes. Check late attacks, simultaneous tracks, stack use under interrupt load, underruns, and the timing of Stop and restart on target hardware. Compare the sound at both edges by ear. No physical or listening result is claimed here.
