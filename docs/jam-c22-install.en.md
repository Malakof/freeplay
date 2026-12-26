# FreePlay Jam C22 · Private Play+ development kit

**Keep this experimental build on your computer. Do not install it or copy it to a card.** The Play+ hardware and listening checks are outstanding. The public test release is [J19](https://github.com/Malakof/freeplay/releases/tag/jam-j19-beta.1). This kit is only for the Play+ 1.3.0 emulator.

Look for **FreePlay Jam C22  1.3.0** in Settings → Firmware. The full version is `1.3.0-FreePlay1.0.2-C22`. [Source revision a30180a](https://github.com/Malakof/freeplay/tree/a30180a61fea797b0167316d789a0fb1748b1dcc) is also recorded in `REVISION`. Read the build report in `PlayPlus_FreePlay.md` and the attributions in `Licences`.

## Verify the files

From your local `PlayPlus-C22` folder, run `shasum -a 256 -c SHA256SUMS`. Expect two OK lines. If either check fails, set the kit aside.

| File | Expected SHA-256 |
|---|---|
| `Installation/Firmware/PlayPlus_FreePlay.ppf` | `c4c0cae6c72cf1a9e508a79dcfe8a748c477222cde0047f9c7725b4424c048dd` |
| `Retour/Firmware/PlayPlus_v1.3.0.ppf` | `535a903dffea93b9e624c7d0f613823812f7f7b1df74c91e93e3e93e8de94876` |

Keep the recovery image separate. It is the official Play+ 1.3.0 image. Back up your projects independently. Keep both PPF files and the ZIP private.

## What to check in emulation

After leaving Vary, check that Save shows **Session saved** and that Redo is still available after an unchanged draw. Test a rapid Stop and Play with Auto Fill. The first automatic accent should arrive on the fourth pass. On a project recovery warning, preserve the project and workspace before making any change.

Use a fresh virtual card per test and copies of projects. Open a factory set after an edited Jam project, then check an older save. Missing settings should remain neutral. A project saved with new features may need Jam to play as intended. Read about [Length gestures](https://github.com/Malakof/freeplay/blob/jam-c22-preview.1/docs/jam-gestures.en.md) and [recovery after a downgrade](https://github.com/Malakof/freeplay/blob/jam-c22-preview.1/docs/jam-j44.en.md#what-happens-at-restart). The [test report guide](https://github.com/Malakof/freeplay/blob/main/docs/TESTING.md#send-a-test-report) explains what to send after an issue. Shift + Back can undo an edit before a diagnostic file is written.
