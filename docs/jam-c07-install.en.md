# FreePlay Jam C07 · Private Play+ development kit

**Keep this experimental build on your computer. Do not install it or copy it to a card.** The Play+ hardware and listening checks are outstanding. The public test release is [J19](https://github.com/Malakof/freeplay/releases/tag/jam-j19-beta.1). This kit is only for the Play+ 1.3.0 emulator.

Look for **FreePlay Jam C07  1.3.0** in Settings → Firmware. The full version is `1.3.0-FreePlay1.0.2-C07`. [Source revision d0894cc](https://github.com/Malakof/freeplay/tree/d0894cc01b213500aa779f2a7f3c1403f6e8e99f) is also recorded in `REVISION`. Read the build report in `PlayPlus_FreePlay.md` and the attributions in `Licences`.

## Verify the files

From your local `PlayPlus-C07` folder, run `shasum -a 256 -c SHA256SUMS`. Expect two OK lines. If either check fails, set the kit aside.

| File | Expected SHA-256 |
|---|---|
| `Installation/Firmware/PlayPlus_FreePlay.ppf` | `98b1ef88163e8b9742ff4500866a7e5f1c1f547eff0d1d1eafd88ad016c8b746` |
| `Retour/Firmware/PlayPlus_v1.3.0.ppf` | `535a903dffea93b9e624c7d0f613823812f7f7b1df74c91e93e3e93e8de94876` |

Keep the recovery image separate. It is the official Play+ 1.3.0 image. Back up your projects independently. Keep both PPF files and the ZIP private.

## What to check in emulation

Select a MIDI track before a busy beat and try the Loop and Reverse pads. Compare the first pad warnings on an empty row and on a row with a gap. Test Mirror with an incomplete pitch pair, then return to zero. See [Loop priority](https://github.com/Malakof/freeplay/blob/main/docs/jam-j39.en.md) and [Mirror](https://github.com/Malakof/freeplay/blob/main/docs/jam-j80.en.md).

Use a fresh virtual card per test and copies of projects. Open a factory set after an edited Jam project, then check an older save. Missing settings should remain neutral. A project saved with new features may need Jam to play as intended. Watch for the [Vary and Length control risks](https://github.com/Malakof/freeplay/blob/f29beec580eee4a5cf59e8fb8a9fb6e6ba2c0b25/docs/jam-gestures.en.md). The [test report guide](https://github.com/Malakof/freeplay/blob/main/docs/TESTING.md#send-a-test-report) explains what to send after an issue. Shift + Back can undo an edit before a diagnostic file is written.
