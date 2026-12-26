# Contributing to FreePlay

You don't need to write code to help. The most useful thing right now is people trying it and telling me what happened.

## Reporting a bug

Please [open an issue](https://github.com/Malakof/freeplay/issues/new/choose). The form asks for your device, what you did and what happened instead. A photo of the screen helps a lot, and so does knowing the last thing you pressed before something froze.

If you have an **original Play**, reports are especially welcome, whether it worked or not. Identify the board if you know it and distinguish hardware from emulation.

## Things that would help most

- **Testing on an original Play, RT or K66.** Use emulation for C24 on these profiles. See [C24 results](docs/jam-campagne.en.md#c24) and the checklist in [docs/TESTING.md](docs/TESTING.md).
- **Checking CC presets.** If you own one of the synths in [`cfw/presets/cc_presets.csv`](cfw/presets/cc_presets.csv), load the preset and tell me if the controls do what the list says.
- **Dropouts.** Include the settings, tracks, USB use and average shown by **Jam → Audio CPU**. Brief peaks can still be missed.
- **Synth tracks and LFOs.** Distinguish the four global sample LFOs from the [Play+ synth patch LFOs](docs/jam-j11.en.md).

## Making your own version

Fork it and go ahead. That's what it's for. [docs/DEVELOPING.md](docs/DEVELOPING.md) explains how to build it and how it fits together, and [docs/FIRMWARE_NOTES.md](docs/FIRMWARE_NOTES.md) lists what's known about the official firmware so far.

Identify the source revision, compiler, profile and test method. Never attach a firmware image or SD dump to an issue. Review crash logs and remove private project names before posting.

## Three rules for pull requests

1. **No Polyend code or firmware in this repository.** No `.ppf` or `.bin` files, no pasted decompiler output, and no code copied out of the official firmware. Addresses and notes on how things behave are fine. This is the rule that keeps the project possible.
2. **Don't rebuild a `.ppf` from scratch.** Change only the bytes you need in the official file's text and update that line's checksum. `cfw/tools/ppf.py` does this for you. Polyend's files use varying record lengths, so writing the file back out wouldn't give an identical result.
3. **Test what you change.** Run the build, which verifies every changed byte, and the test for the feature you touched. Say in your pull request what you tested and whether it was on hardware or the virtual device.

## License

By contributing, you agree that your contribution is shared under this project's MIT license. Preset data in `cfw/presets/` stays under CC BY-SA 4.0, as it's derived from MIDI Guide data. See [LICENSE](LICENSE) and [NOTICE](NOTICE.md).
