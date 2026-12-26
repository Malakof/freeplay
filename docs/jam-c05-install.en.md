# FreePlay Jam C05 · Private Play+ development kit

**Keep this experimental build on your computer. Do not install it or copy it to a card.** The Play+ hardware and listening checks are outstanding. The public test release is [J19](https://github.com/Malakof/freeplay/releases/tag/jam-j19-beta.1). This kit is only for the Play+ 1.3.0 emulator.

Look for **FreePlay Jam C05  1.3.0** in Settings → Firmware. The full version is `1.3.0-FreePlay1.0.2-C05`. [Source revision eef7eaa](https://github.com/Malakof/freeplay/tree/eef7eaac76c1f0bb6fdbc4261c5cd2dbdae1eb97) is also recorded in `REVISION`. Read the build report in `PlayPlus_FreePlay.md` and the attributions in `Licences`.

## Verify the files

From your local `PlayPlus-C05` folder, run `shasum -a 256 -c SHA256SUMS`. Expect two OK lines. If either check fails, set the kit aside.

| File | Expected SHA-256 |
|---|---|
| `Installation/Firmware/PlayPlus_FreePlay.ppf` | `75b862e3481ab572edba19c6ded99349e8f37fc068cf1b0a7ba0d5aef001bf51` |
| `Retour/Firmware/PlayPlus_v1.3.0.ppf` | `535a903dffea93b9e624c7d0f613823812f7f7b1df74c91e93e3e93e8de94876` |

Keep the recovery image separate. It is the official Play+ 1.3.0 image. Back up your projects independently. Keep both PPF files and the ZIP private.

## What to check in emulation

Follow the [Pulse Avoid exercise](https://github.com/Malakof/freeplay/blob/main/docs/jam-j61.en.md). Verify the target and source rows, cancel with Shift + Move anticlockwise and open a project with no Jam settings. Expect Pulse Avoid Off. Use the [report checklist](https://github.com/Malakof/freeplay/blob/main/docs/TESTING.md#send-a-test-report) to record the last gestures.

Use a fresh virtual card per test and copies of projects. Open a factory set after an edited Jam project, then check an older save. Missing settings should remain neutral. A project saved with new features may need Jam to play as intended. Watch for the [Vary and Length control risks](https://github.com/Malakof/freeplay/blob/f29beec580eee4a5cf59e8fb8a9fb6e6ba2c0b25/docs/jam-gestures.en.md). The [test report guide](https://github.com/Malakof/freeplay/blob/main/docs/TESTING.md#send-a-test-report) explains what to send after an issue. Shift + Back can undo an edit before a diagnostic file is written.
