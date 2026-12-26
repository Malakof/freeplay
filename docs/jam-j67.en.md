# Changing sections with Mute and Solo

Tap column 17 to mute a track. Tap column 18 to solo it. Hold Shift and
press Audio/MIDI to change banks. Each bank keeps its own mutes.

Try muting Sample tracks 1 to 3, changing banks, muting MIDI tracks 1
to 3, then switching back. Count six pad presses and two pairs of button
presses. To bring the tracks back, repeat the same sequence. Check which
tracks were already muted before starting. Tapping one again opens it.

Solo keeps manual mutes in place. If the only soloed track is muted,
there are no new notes from those tracks. MIDI controls can keep moving.
In particular, an external filter mapped to CC74 may still change while
the notes are muted. Check the receiving device before relying on silence.

## What the test covers

`cfw/tests/vdev_j67_mutes.py` drives the grid during playback. It checks
the bank, Mute and Solo masks, unchanged selection, variation controls,
step data and saved settings. It checks the virtual Jack driver for four
MIDI tracks, follows CC74 separately and pairs every captured Note On
with its Note Off. Sample mutes are checked through their mask only.

On all three emulated profiles the scripted sequence took 1,582 ms with
fixed waits. Each run paired 102 notes across the whole exercise. Both
Shift release orders worked. The held and repeated pad checks run stopped.

This measures scripted input and MIDI output. It does not measure a
player's speed, external device timing or missed actions on stage. Check
Loop, neighbour conditions, program changes and held bank changes
separately. A ten-minute hardware trial with the current controls is
still needed to evaluate whether grouped mutes would help.
