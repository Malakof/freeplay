# Beat detector on the original Play

[Try Beat on the original Play in C10](jam-j35b.en.md) · The comparison below predates the panel prototype.

The original Play keeps manual slicing. Use the encoder to set the slice count. Shift + Back restores the previous cuts. This study adds no Beat button or new project field.

## Detector experiment

The engineering probe builds an experimental universal Play image with two additional test entry points. The existing Play+ detector is the reference. Both RT and K66 call the detector directly from the ARM emulator. The panel cannot trigger it. The probe leaves the normal target definitions unchanged.

Use a new private output directory in the existing emulator environment. Keep the two patched reference images and their three link maps in BASELINE. Run from the repository root.

```sh
export PYTHONPATH="$PWD/cfw/vdev:$PWD/cfw/tests:$PWD/cfw/tools"
python3 cfw/tests/test_j35_detector.py "$BASELINE" "$EXPERIMENT" --build
```

To repeat the comparison on the same pair of builds, omit `--build`. Use the experimental image only in the emulator.

The six calibration signals cover one stereo bar, two mono bars and two stereo bars at 170 BPM at both 44.1 and 48 kHz. The probe compares all 156 bytes of detector state after every pass and the 16 sensitivity lists, including late cuts. The fixture supplies both planes in test memory. The two-bar mono and stereo versions share the same attack times and strengths. They intentionally give identical results. All six matched Play+. Manual slice count edits and Undo passed on both original Play profiles before and after the link change.

In this experiment the RT image consumed an additional 792 bytes in the third font region and the K66 image 784 bytes in the fourth. Append headroom stayed at 500 and 7,056 bytes respectively. The detector, peak retention helper, threshold picker and constant table account for 788 bytes on RT and 784 bytes on K66. The net RT region growth includes another four bytes. The experiment leaves the normal target files untouched. No byte-for-byte rebuild of both production images is claimed. The 156-byte scan is allocated by the probe. No detector state is allocated by the regular firmware.

## Remaining work

A full Beat screen would increase the original Play Slicer allocation from 664 to 912 bytes. Allocate analysis storage separately so that manual editing remains available if allocation fails. Use the same rate and channel eligibility checks for analysis and audition. Check that the loader owns every channel through audition, apply and cancellation. The current detector experiment bypasses residency and provides no evidence about real SD playback, CPU deadlines or pad attacks.

Detector parity tests the same algorithm on different CPUs. It cannot establish onset quality on noisy or sustained recordings, simultaneous channels or more than 31 candidate cuts. Before changing either panel, require safe rejection of truncated, missing and over-limit data, and exercise identity changes, both release orders, preview, Apply and Undo. Measure the stack, peak audio time and underruns with other tracks running on each board. Listen to the slice edges on hardware. No such hardware claims are made here.
