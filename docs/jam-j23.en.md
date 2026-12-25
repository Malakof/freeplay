# J23 · Unipolar LFO

[Français](jam-j23.fr.md) · [Guide](../README.md) · [Matrix](../README.md#lfos-and-matrix) · [Progress in French](jam-campagne.fr.md)

**In development for Play+, Play RT and Play K66.** Choose **Uni** to open a low-pass filter from its current setting and return to it. With **Bi**, modulation moves on both sides of the starting value. This choice applies to every route from the selected LFO.

[![Bipolar LFO · Play+](https://cdn.jsdelivr.net/gh/Malakof/freeplay@3a34c0c56d72849772dd8f9d793ea8967705fd07/screens/jam/lfo-bi.png)](../screens/jam/lfo-bi.png)

[![Unipolar LFO · Play+](https://cdn.jsdelivr.net/gh/Malakof/freeplay@3a34c0c56d72849772dd8f9d793ea8967705fd07/screens/jam/lfo-uni.png)](../screens/jam/lfo-uni.png)

## Give a loop some movement

1. Pick a sustained sound on a sample track. Set its low-pass filter halfway open. Leave other modulation off this filter for the first listen.
2. Open **Menu → LFO**. The top key cycles through the four LFOs. Select the track with its rightmost pad. Choose **Sine**, a slow rate, **DEPTH → 100%** and **RETRG → Play**.
3. Turn the encoder to **POL**, the sixth box, just after RETRG. Click, turn right for **Uni**, then click again. The centre line on the scope represents the starting value. The unipolar signal stays on or above that line.
4. Hold **MAP**, touch **Filter** and let go of the knob. A new route starts at **+50**. Start playback. The filter should open and return to its original setting.
5. To reverse the movement, hold **MAP** and turn **Filter** to **−50**. The same curve now closes the filter. Try **Drift** for a less regular pattern.

**DEPTH** sets the overall amount from 0 to 100%. In **Matrix**, each route has its own amount from −100 to +100. One LFO can open a filter on one track and close another on a second track. The scope shows the source before the sign and amount of each route. Other LFOs can add to the same destination.

## Restart, restore and save

- With **Uni** and **RETRG → Play**, **Sine** and **Tri** start at the minimum of the curve each time playback starts. **Drift** keeps its own starting point. **RETRG → Off** lets the cycle run freely.
- To return to the original behaviour, select **POL**, click, turn left to **Bi** and confirm. Switching polarity during playback can cause a jump. To remove the new route from this example, hold **MAP**, touch the knob and let go without turning. If you adjusted a route that already existed, simply restore its previous amount.
- The project stores polarity with the LFO settings. Older projects start in **Bi**. J19 ignores **Uni** and plays the LFO as bipolar. Keep a project copy before switching versions.
- This setting applies to global sample LFOs and LFO-to-LFO rate modulation. [Play+ patch LFOs](jam-j11.en.md) remain independent. **POL** leaves the filter type unchanged.

## Checks to reproduce

Compare **Bi** and **Uni** with [vdev_polarity.py](../cfw/tests/vdev_polarity.py). For older files, all seven shapes and Filter at ±50, compare the J19 beta and the development build with [test_j23_lfo.py](../cfw/tests/test_j23_lfo.py). On hardware, also listen while removing a route and playing a step lock at the filter limit, then reload a project copy.

Inspired by [envyu’s LFO](https://github.com/envyuu/play-envyu/blob/f82b95f/fw/lfo.c).
