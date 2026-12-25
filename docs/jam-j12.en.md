# J12 · Looping random gate and velocity

[Français](jam-j12.fr.md) · [Jam menu](jam-j11.en.md) · [Torso T‑1 reference](https://docs.torsoelectronics.com/t1/parameter-reference/setup/random-rate/)

On a 16-step MIDI bassline, set **Menu → Jam → Random Steps** to 5. Select the track and choose **Randomize → Type → Loop Gate**, just after Scatter Steps. Increase the amount. Five duration offsets repeat across the grid. A rest occupies its position and the contour starts over on step one. The final group is therefore incomplete on a 16-step track.

- **Gate Pattern** and **Vel Pattern** each offer sixteen draws A to P. Change a letter to reroll just that target. Return to a previous letter to recover the same contour on that track. Defaults are 16 steps and A for both letters.
- **Loop Gate** changes length by up to an eighth note in either direction. **Loop Velocity** changes strength by up to 48 units. Values stay in range. No Note and lock-only steps are protected.
- Return to 0% to cancel. **Save** writes what you heard. **Back**, then **Shift + Back** undoes that write. To combine both, commit length first and adjust velocity next. Menu settings last for the session. Applied values persist when you save the pattern.

Committing a contour twice adds its offsets twice, up to the parameter limits. To compare two letters from the same starting point, undo the first application.
