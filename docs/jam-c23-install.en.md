# FreePlay Jam C23 · Private Play+ development kit

**Keep this experimental build on your computer. Do not install it or copy it to a card.** The Play+ hardware and listening checks are outstanding. The public test release is [J19](https://github.com/Malakof/freeplay/releases/tag/jam-j19-beta.1). This kit is only for the Play+ 1.3.0 emulator.

Look for **FreePlay Jam C23  1.3.0** in Settings → Firmware. The full version is `1.3.0-FreePlay1.0.2-C23`. [Source revision 9556d24](https://github.com/Malakof/freeplay/tree/9556d24b3baf087e4cb81cd164a64365fdb26e5a) is also recorded in `REVISION`. Read the build report in `PlayPlus_FreePlay.md` and the attributions in `Licences`.

## Verify the files

From your local `PlayPlus-C23` folder, run `shasum -a 256 -c SHA256SUMS`. Expect two OK lines. If either check fails, set the kit aside.

| File | Expected SHA-256 |
|---|---|
| `Installation/Firmware/PlayPlus_FreePlay.ppf` | `4956f616abdfc29019d633a5387533437ab10476e40dcd8be4514ede4798f1b6` |
| `Retour/Firmware/PlayPlus_v1.3.0.ppf` | `535a903dffea93b9e624c7d0f613823812f7f7b1df74c91e93e3e93e8de94876` |

Keep the recovery image separate. It is the official Play+ 1.3.0 image. Back up your projects independently. Keep both PPF files and the ZIP private.

## What to check in emulation

Try alternating two variations with Chain, then return to a single row. Turn Chain off and try Fill Mutate with Shift and a touch of Chance. Use LFO1 Filter Locks only with VAP on Synth 1. Check the original value after Stop. Leave the USB Grid and Accent Reply modes off until you have a dedicated receiver.

Use a fresh virtual card per test and copies of projects. Open a factory set after an edited Jam project, then check an older save. Missing settings should remain neutral. A project saved with new features may need Jam to play as intended. Read about [Length gestures](https://github.com/Malakof/freeplay/blob/jam-c23-preview.1/docs/jam-gestures.en.md) and [recovery after a downgrade](https://github.com/Malakof/freeplay/blob/jam-c23-preview.1/docs/jam-j44.en.md#what-happens-at-restart). The [test report guide](https://github.com/Malakof/freeplay/blob/main/docs/TESTING.md#send-a-test-report) explains what to send after an issue. Shift + Back can undo an edit before a diagnostic file is written.
