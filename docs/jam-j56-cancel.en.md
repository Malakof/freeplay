# Stay on the current variation

In FreePlay Jam, you can withdraw a variation change while the track is still playing its old loop.

1. Open a track’s variations with its third side pad.
2. Start playback with the first variation active. Tap the second variation to queue it.
3. Before the track wraps, tap and release the first variation on its own. Use a short tap of less than 280 ms. The track keeps playing the first variation.

Choose another slot to replace a queued choice. The same gesture works when the pending slot is empty and when a different variation is playing. Each row has its own wrap point. With 15 and 16 steps, the shorter row reaches its boundary first.

Release timing matters. If the track has already changed when you lift your finger, the original controls can queue a return for the following loop. Stop applies any change that is still queued.

## Other gestures

In C16 a held Mute, Solo, Variations or Select pad on any row takes priority over cancellation. Release it first. In C13 and C14 a side pad on another track could keep its own function while still allowing cancellation.

Use the step grid on the playing pattern, with its normal parameter screen visible. Close Fill, turn Live Rec off and let any queued pattern change finish first. Release the other pads and panel keys first. Holding the pad, pressing another key or turning a control during the tap leaves the factory controls in charge. Copy and Paste keep their ordinary roles. If a side pad or button release is missed, press and release that control again before trying the tap again.

This adds no menu and stores no preference. Open and New clear the gesture and the record of held buttons and side pads. Release the keys before starting again. The gesture does not change the stored steps of either variation.

## Checks

The direct ARM test in `cfw/tests/test_j56_cancel.py` exercises both banks, short and long presses, other held keys, lost releases and a completed switch. `cfw/tests/test_j61_load.py` checks Open, Save As and New with in-memory project files.

`cfw/tests/vdev_j56_cancel.py` uses two MIDI tracks and the emulated Jack driver. `cfw/tests/vdev_j56_chords.py` checks a Sample row, Copy in both orders and a press spanning the wrap. `cfw/tests/vdev_j56_edits.py` checks the four side columns and reads both variations back after edits and another request. These checks cover emulation. Timing on a physical panel and a listening test with a receiving instrument remain open.

[The edit check](../cfw/tests/vdev_j56_edits.py) compares both variations after editing them, withdrawing a switch and asking for the same change again. [Combined checks](jam-campagne.en.md#c16).
