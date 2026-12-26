# FreePlay Jam C06 · Private Play+ development kit

**Keep this experimental build on your computer. Do not install it or copy it to a card.** The Play+ hardware and listening checks are outstanding. The public test release is [J19](https://github.com/Malakof/freeplay/releases/tag/jam-j19-beta.1). This kit is only for the Play+ 1.3.0 emulator.

Look for **FreePlay Jam C06  1.3.0** in Settings → Firmware. The full version is `1.3.0-FreePlay1.0.2-C06`. [Source revision e7655ba](https://github.com/Malakof/freeplay/tree/e7655babb1b04f1390a55e7b4a800c081bdfe830) is also recorded in `REVISION`. Read the build report in `PlayPlus_FreePlay.md` and the attributions in `Licences`.

## Verify the files

From your local `PlayPlus-C06` folder, run `shasum -a 256 -c SHA256SUMS`. Expect two OK lines. If either check fails, set the kit aside.

| File | Expected SHA-256 |
|---|---|
| `Installation/Firmware/PlayPlus_FreePlay.ppf` | `b4f41094906cdb938fadf768be0fcd69ae28d99c0d07d49091911a2bb317e38c` |
| `Retour/Firmware/PlayPlus_v1.3.0.ppf` | `535a903dffea93b9e624c7d0f613823812f7f7b1df74c91e93e3e93e8de94876` |

Keep the recovery image separate. It is the official Play+ 1.3.0 image. Back up your projects independently. Keep both PPF files and the ZIP private.

## What to check in emulation

On a copy, select a single track, choose Vary, and raise the amount to 100%. Follow [Vary Run](https://github.com/Malakof/freeplay/blob/main/docs/jam-j60.en.md). At the fifth loop, check the new draw. A plain Save during Run freezes it. Check for Vary, stop transport and press Save again only if you intend to write that draw. For the [Redo test](https://github.com/Malakof/freeplay/blob/main/docs/jam-c0r.en.md), keep the Vary editor open at 0%. Save from home can still clear Redo.

Use a fresh virtual card per test and copies of projects. Open a factory set after an edited Jam project, then check an older save. Missing settings should remain neutral. A project saved with new features may need Jam to play as intended. Watch for the [Vary and Length control risks](https://github.com/Malakof/freeplay/blob/f29beec580eee4a5cf59e8fb8a9fb6e6ba2c0b25/docs/jam-gestures.en.md). The [test report guide](https://github.com/Malakof/freeplay/blob/main/docs/TESTING.md#send-a-test-report) explains what to send after an issue. Shift + Back can undo an edit before a diagnostic file is written.
