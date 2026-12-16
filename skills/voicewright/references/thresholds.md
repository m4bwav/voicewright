# What the numbers mean

Heuristics, not verdicts. A person's ear decides.

## Identity: CAM++ cosine (`cast`, `library`, `line`)

Calibrated 2026-11-04 on Mini LibriSpeech dev-clean-2 (CC BY 4.0): 26 real speakers, 4 clips each, median 8 s, single-clip pairs.

| pairs | p1 | p5 | median | p95 | p99 | extreme |
|---|---|---|---|---|---|---|
| same speaker (156) | 0.594 | 0.660 | 0.818 | 0.926 | 0.938 | min 0.569 |
| different speakers (5,200) | -0.085 | -0.025 | 0.133 | 0.366 | 0.464 | max 0.625 |

- `cast_fail` and `library_fail` 0.55: 0% of same-speaker pairs fell below it; 0.06% of different-speaker pairs reached it.
- `cast_warn` 0.45: 1.4% of different-speaker pairs reach it. A warning means listen.
- `line_floor` 0.55. With 5 or more lines, the bar rises to the batch's mean minus 2 SD.

Generated voices, one listener, 2026-11-04: Mark heard six Qwen3 dwarf clone lines as one person, including one at 0.350 that the check flagged. So DRIFT below the bar on a generated line means listen, not reject. The floor is unchanged: one take and one listener do not recalibrate it.

`line` also prints `LISTEN:` warnings that never change the exit code: `PITCH` over 4 semitones from the reference, and `SLOW` or `FAST` outside 1.5 to 4.5 words per second, using `text` from the `.json` beside the clip. Starter values, uncalibrated, set from the lab's runaway line (+11.6 semitones, 1.3 words per second).

Generated voices, measured 2026-11-05 on three engines, 66 short clips of four invented voices, line against line (88 same-voice pairs, 362 different): same median 0.736, min 0.457, 11% under 0.55; different median 0.153, p95 0.431, 0.3% at 0.55 or over. So `cast_fail` holds on generated voices. `line_floor` over-flags them, and by engine: 0% under it for Chatterbox, 21% and 38% for VoxCPM2, so compare a generated line within its engine and listen. No threshold changed. "Same voice" here means cloned from one reference; only a few were heard.

VIPBench data is CC BY-NC 4.0 per its dataset card (read 2026-11-06); no threshold here comes from it.

Why a person's ear still decides: VIPBench (Tang and Groh, arXiv 2611.05638, read 2026-11-06), 124,876 same-or-different judgments from 1,290 listeners, mostly unfamiliar with the speakers. Listeners said "different" to 41% of real-against-clone same-speaker responses, but also to 31% of real-against-real ones, and "same" to 26% of different-speaker real pairs. So the clone penalty is about 10 points, and a single listener's "not the same" is weak evidence alone; ask more than once. No model reached the noise ceiling (best 61% of explainable variance), and the paper recommends no fixed cosine cut-off. CAM++ was not among its eleven models, and nearly all clones came from one engine (Cartesia Sonic 3), so none of these numbers transfers to ours. No threshold changed.

Limits for the first table: clean read English speech of real people, not TTS, not acted, not short lines. Clones can fool speaker models, so a pass never proves a voice is good or right. Use one model only; scores do not transfer to other models. Thresholds on generated voices: see the lab note in `ai-docs/research/`.

## Clip faults (`measure`)

| check | value | basis |
|---|---|---|
| no speech | under 0.2 s of 50 ms frames above -50 dBFS RMS once the DC offset is removed; a hard fault in `measure` and `takes`, and `words` scores it WER 1.0 (CHECK) without asking ASR | starter value: 10 dB over the ACX -60 noise limit, so a compliant floor never counts as speech. Checked 2026-12-14 on synthetic silence, a 0.25 DC offset and -70 dBFS hiss (all 0.0 s) and on 4 s cuts of the published pilot sample (2.25 to 2.9 s, the quietest at -38 dB speech RMS). Louder non-speech (hum, hiss over -50 dB) passes it; the noise-floor check and ASR catch those. Idea: crunchymurmur-transcription (MIT), no-speech decided before inference |
| clipping | peak at -0.1 dBFS or over 2 clipped samples | arithmetic |
| noise floor | fail over -40 dB, warn over -60 dB | -60 is the ACX limit; -40 is a starter value, uncalibrated |
| phrase level jump | 6 dB | starter value, uncalibrated |
| tail | 0.5 s | starter value from reports of junk in tails |
| sibilance | 5-9 kHz above 1-4 kHz | starter value, uncalibrated |
| steady tone | 8 dB over baseline, on 30 s or more (every short take falsely flagged in the lab) | one measured Qwen3 case, 10 dB before a notch |
| flat read | pitch range under 2.5 semitones | starter value; research links low variation to lower ratings |

No validated script detects metallic sound. `flatness_4_8k` and `hf_cutoff_hz` are reported for comparing takes, with no pass mark. NISQA weights are non-commercial, so it is not bundled.

`formants_hz` is the median F1 to F3 by LPC on the loudest 30 ms frames, resampled to 10 kHz (order 12, the rate in kHz plus 2, so every source rate is measured alike). It is reported with no pass mark, for comparing takes of one voice saying similar text: vowels move it, so different lines differ with no fault. Synthetic vowels only so far, uncalibrated on speech. Any spectral number holds only at the same settings: Sueur (2018, 10.1.6.1) shows one sound's Q running from about 9 to 43 as the window grows, so never compare `flatness_4_8k` across clips of different sample rates, since the window here is a fixed sample count.

Two recordings of the same words need aligning before a frame-by-frame score; dynamic time warping does that, and it is why MCD cannot score a new line (Sueur 2018, 17.3).

Pitch and pace are not identity. Measure a dry line, never a mix.

## Words and takes (`words`, `takes`, `splice`)

| check | value | basis |
|---|---|---|
| `words` error cap (`wer_warn`, `--max`) | WER or CER 0.15 | starter value, uncalibrated; the Ampixa open-tts-leaderboard harvest (2026-11-28) plan. Held-out check 2026-11-28, faster-whisper base, one SAPI line: clean 0.000, tail cut at 2.2 s 0.364 |
| `takes` error cap (`--max`) | WER 0.05 | starter value, uncalibrated; Seed-TTS and E2 TTS report WER on read speech with large ASR models |
| critical words (`words`, `takes`; `--no-critical` turns it off) | the script and the transcript disagree on how often a number is said, on how many negations there are (no, not, never, nor, without, nobody, nothing, n't forms), or on a term listed for the line (`critical` in the line list, `--critical` for every line): CHECK in `words`, a drop in `takes`, whatever the error rate | no value to tune: one such word changes what the line says, and in a line of 7 words or more it stays under the 0.15 cap. Counts, not positions. Numbers compare as spoken (12 is twelve), `do not` matches `don't`, and two, four, eight and one match the words that sound the same. Checked 2026-12-16 on transcripts with one word changed by rule, no audio and no ASR: 22 own lines, 40 of 40 changed numbers, negations and names passed before and 0 after; held out, 98 transcript lines from the Minutes test fixtures, 136 of 147 passed before and 0 after; 0 of 292 unchanged, reformatted or plain-slip transcripts gained a flag. Not measured: how often ASR mishears a number or a negation in a good take, so a critical CHECK means listen, like every other. Numbers and negations are English lists and run with `--lang en` or no `--lang`; listed terms run in any language; character scoring (CJK) has none. Idea: the speech scoring of Minutes (MIT), which counts such phrases beside WER |
| wrong language (`wrong_lang_prob`) | whisper detects another language than `--lang` at 0.5 or more: WRONGLANG | starter value, uncalibrated; idea from the Ampixa hindi-leak-detector harvest |
| abstain (`asr_min_s`, `asr_min_logprob`) | clip under 1.0 s, or whisper mean log-prob under -1.0: UNSCORED | 1 s from the hindi-leak plan; -1.0 is whisper's own default log-prob cut |
| pace band (`--band`) | 20% from the line's median chars per voiced second | starter value, uncalibrated; only used without transcripts, needs 3 or more takes |
| length fit (`--tol`) | 10% of the target | starter value from one read-only lab run on 16 IndexTTS takes |
| splice seam | 6 dB jump, patch level within 1 dB | the phrase-jump value; arithmetic |

`words` normalises both sides the same way: lower case, no punctuation, whole numbers to words, a few abbreviations (Mr, Dr, St). CJK text scores per character. Never a verdict: WRONGLANG says what language whisper heard, not the accent; fine accent stays a native listener's call (references/design.md). WER depends on the ASR model and its text normalising, so compare caps only within one ASR. Short lines swing hard: one wrong word in a four-word line is 0.25. A skipped or repeated word moves pace, so a pace outlier means listen. Calibrate both on lab takes with known faults before trusting a drop. Ranking takes on similarity alone pulls other scores down (Llasa, arXiv 2502.04128), so gates come first and a person picks.

## Published scores

MOS is opinion of quality, CMOS a head-to-head with another system or a recording, SMOS similarity to a reference. Compare them only within one test. A high MOS says nothing about identity, and MCD and SDR need a recording of the same words, so they cannot score a new line.
