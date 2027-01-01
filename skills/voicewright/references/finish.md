# Finishing

Order: pick the cleanest take, trim, fix faults a check found, match EQ between sources, add room tone, level for the destination.

- **Denoise only on evidence.** No direct test of denoisers on TTS output was found in research. Our one test: ffmpeg `afftdn` on two clean takes, one listener could not tell them from the originals, so it gained nothing and showed no harm. Generative enhancers can invent sound and were not tested. Default: do not denoise unless `measure` reports noise; compare before and after blind.
- A steady tone across a joined track: `ffmpeg -af equalizer=f=<Hz>:t=h:w=30:g=-12`. Measure on the join, not per take; never trust a line in a spectrogram picture.
- Room tone: one shared bed under all lines of a scene hides dead digital silence and the steps between separate renders. Set it 30 to 35 dB under the speech (-50 to -55 dB with speech at -20), not lower. In 258 generated lines (17 sets, several engines) the line's own background stood more than 3 dB out of a bed at -60 dB in 9 %, at -55 in 4 %, at -50 in 2 %; at least one such line was in 10, 6 and 3 of the sets. A second draw (122 lines, 10 sets) gave 5, 2 and 0 %. What stands out is mostly breaths and tails in the pauses, not hiss. `measure` names them: `noise_floor_db` minus `speech_rms_db` above the bed's distance (it also warns about the joined track, whose bed is over -60 dB by choice). Take another render of that line. An audiobook may not have such a bed (ACX: noise at -60 dB or lower), so there the other render is the only way. Listen for the join on full-range speakers or headphones: a step in the lows is the one a small speaker hides.
- Short clips: use `--short`, because loudness normalization misjudges them, then set the level by ear.

| destination | target | note |
|---|---|---|
| acx, audiobook | RMS -23 to -18 dB, peak -3 dB, noise -60 dB, 44.1 kHz | ACX requires human narration unless authorized: do not advise upload otherwise |
| narration | -16 LKFS +/-1, -1 dBTP | Apple podcast spec |
| film | -27 dialogue-gated, -2 dBTP | streaming delivery, from secondary sources |
| game | keep lines even; -24 console, -18 mobile apply to the whole mix | not per line |
| web | -16 LUFS, -1 dBTP | common practice |
