# J24 · Jam LED palettes

[Guide](../README.md) · [Pulses](jam-j20.en.md) · [Perform](jam-j6.en.md) · [Progress](jam-campagne.en.md)

**In development for Play+, Play RT and Play K66.** Open **Menu → Jam → LED palette**. In the J24 screenshots this row follows **Pulse Tools**. In **A01 (J43a)** it follows **Audio CPU**. Click, select a palette and click again. Try **Red-Green** if you find red and green hard to tell apart, or **Blue-Yellow** if blue and yellow are difficult. The names refer to the colours you have trouble distinguishing.

[![LED palette · red-green](https://cdn.jsdelivr.net/gh/Malakof/freeplay@b2d616706531a9b747f5fe6269430d9f6273407b/screens/jam/palette-red-green.png)](../screens/jam/palette-red-green.png)

[![LED palette · blue-yellow](https://cdn.jsdelivr.net/gh/Malakof/freeplay@b2d616706531a9b747f5fe6269430d9f6273407b/screens/jam/palette-blue-yellow.png)](../screens/jam/palette-blue-yellow.png)

## Pad colours

| Jam indicator | Default | Red-Green | Blue-Yellow |
|---|---|---|---|
| Pulses, free hit | Turquoise | Cyan | Green |
| Pulses, pinned hit | Bright pink | Bright amber | Bright red |
| Pulses, pinned rest | Dim pink | Dim amber | Dim red |
| Groove, accent / softer hit | Pink / dim purple | Bright / dim amber | Bright / dim red |
| Phrase, pitch movement alone | Turquoise | Cyan | Green |
| Perform, sample / MIDI flash | Green / pale pink | Amber / light blue | Green / light red |
| Randomize, moved step in preview | Turquoise | Cyan | Green |

In **Pulses**, the white cursor takes precedence. In **Perform**, the indicator on a muted track is dimmer. Internal Play+ synth tracks belong to the MIDI bank. In a **Randomize** preview, a moved lock is dimmer than a hit. **Groove** and **Phrase** colours require **Advance → Grid**. Accents take priority over pitch movement.

Only the Jam indicators change. The blue side selection, playhead, Matrix, synth engine colours and your track and folder colours stay as they are. Some grid states may still be hard to distinguish.

## Compare and restore

1. On a 16-step track, enter a hit on step 1. Enable **Pulse Tools → On** and select the whole track. Hold **Shift** and turn **Repeat** right to pin the hit. Advance one click with **Sample Attack** and pin the rest at step 2 the same way.
2. Move the cursor one more click to uncover both positions. Add three hits with **Shift + Track Length**. Compare the three palettes without editing the steps. **Shift + Move left** cancels the preview.
3. Choose **Default** to restore the usual indicators. The choice lasts for the session and returns to **Default** on restart. The option makes no project edits and needs no Undo.

## What the emulator checked

On all three **C02-p2** [virtual panels](../cfw/tests/vdev_palette.py), the menu cycled through Red-Green, Blue-Yellow and Default during a Pulses preview. The pinned hit and pinned rest changed colour while the cursor stayed white. Returning to Default restored all 16 pad colours. The 64 steps on that track and the 2,376 bytes of project settings stayed identical.

On **C18-p1**, the [linked ARM check](../cfw/tests/test_j24_restart.py) ran the menu callback with a simulated selection. Opening a different project kept the palette. Running the display boot hook with Red-Green or Blue-Yellow still in memory restored the Default index on Play+, Play RT and Play K66. Separate snapshots from normal virtual boots showed the initial Default setting before any palette selection. The check used simulated allocations and files. It did not run a full restart from the reset vector after changing the palette.

The test called the LED hook directly and recorded the primary RGB value passed to the LED driver for Pulses, Groove, Phrase and Perform. The selected side pad stayed blue. Ordinary lock steps stayed dim on sample rows 1, 2, 5 and 6. Muting one of two lit rows dimmed only its Perform flash in the matching bank. For moved hits and locks, the [preview check](../cfw/tests/test_j24_palette.py) compared the RGB values returned by `cfw_preview_led` with expected values. It used fixed reference colours for the J19 defaults and did not exercise the full preview display path.

## Hardware check required

The [RGB test](../cfw/tests/test_j24_palette.py) compares commands sent to the LEDs. It cannot measure physical brightness. On each board, compare bright and dim pairs in stage lighting and daylight, then check Perform indicators with and without mute, ideally with affected musicians. Physical LED readability still needs validation.

Inspired by [envyu’s settings](https://github.com/envyuu/play-envyu/blob/f82b95f/fw/usbmenu.c).

Separate design and test notes · [J24](slices/j24.en.md)
