# What the numbers mean

Heuristics, not verdicts. A person's ear decides.

## Identity: CAM++ cosine (`cast`, `library`, `line`)

Measured on Mini LibriSpeech dev-clean-2 (CC BY 4.0), 26 real speakers, clip against clip: all 1,089 clips, 2026-12-22. Shares are averaged over speakers. The first run (2026-11-04, four clips a speaker) was too kind: it had no same-speaker pair under 0.55.

| pairs | p1 | p5 | median | p95 | p99 | extreme | 0.45 | 0.55 |
|---|---|---|---|---|---|---|---|---|
| same speaker | 0.481 | 0.573 | 0.761 | | | min 0.186 | 0.5% under it | 2.7% under it |
| different speakers | | | 0.128 | 0.342 | 0.431 | max 0.632 | 1.1% reach it | 0.1% reach it |

Short lines score low by themselves. Against a reference of 6 s or more, the right speaker falls under 0.55 in 15% of lines under 2 s, 4% at 2 to 3 s, 2% at 3 to 4 s, and 0.5% or less above 4 s.

- `cast` and `library`: FAIL at `cast_fail` and `library_fail` 0.55, a warning at `cast_warn` 0.45, which means listen.
- `line` says DRIFT when another voice of the bible is nearer, or under `line_low` 0.45. A voice alone in its bible needs `line_floor` 0.55. Speaker models compare well and judge badly at a limit: in SpeakerSleuth (arXiv 2601.04029) they picked the right one of three in 83 to 99% of cases, and told consistent from inconsistent dialogues at a limit in 52 to 65%. On the clips above, bible of 4, before and after 0.9.0: good lines flagged 2.7% and 0.5%, swapped voices missed 0.1% and under 0.01%, voices from outside the bible missed 0.1% and 1%. On 100 generated clips (five engines, four invented voices): 5 good ones flagged before and none after, 2 of 300 swaps missed before and none after.
- `LISTEN:LOW` marks a passing line under 0.55 or, from 6 lines on, more than 2 SD below the batch's mean. That batch bar said DRIFT before 0.9.0 and failed 47% of good batches of 10 and 87% of 30, since every batch has a lowest line. Now 4% and 11% fail. In 90 generated lines it marked 6, all in the right voice, 3 of them with garbled words.
- A voice that scores 0.55 or more against the one checked, or has no reference clip, is named and left out of the comparison. Run `cast`.

`line` also prints `LISTEN:PITCH` over 4 semitones from the reference, and `LISTEN:SLOW` or `LISTEN:FAST` outside 1.5 to 4.5 words per second, using `text` from the `.json` beside the clip. Starter values, uncalibrated, set from the lab's runaway line (+11.6 semitones, 1.3 words per second). No `LISTEN` mark changes the exit code.

Generated voices, line against line (2026-11-05, three engines, 66 short clips of four invented voices): same median 0.736, min 0.457, 11% under 0.55; different p95 0.431, 0.3% at 0.55 or over, so `cast_fail` holds for them. One listener heard six Qwen3 dwarf lines as one person, one of them at 0.350. So DRIFT on a generated line means listen, not reject.

Why a person's ear still decides: VIPBench (Tang and Groh, arXiv 2611.05638), 124,876 judgments from 1,290 listeners, mostly unfamiliar with the speakers. They said "different" to 41% of real-against-clone pairs of one speaker, but also to 31% of real-against-real pairs, and "same" to 26% of different speakers. One listener's "not the same" is weak evidence alone; ask more than once. No model explained more than 61% of what listeners agree on, and the paper recommends no fixed cut-off. Its data is CC BY-NC, so no threshold here comes from it.

Limits of the table: clean read English of real people, not TTS, not acted. Clones can fool speaker models, so a pass never proves a voice is good or right. Use one model only; scores do not transfer to another.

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
| critical words (`words`, `takes`; `--no-critical` turns it off) | the script and the transcript disagree on how often a number is said, on how many negations there are (no, not, never, nor, without, nobody, nothing, n't forms), or on a term listed for the line (`critical` in the line list, `--critical` for every line): CHECK in `words`, a drop in `takes`, whatever the error rate | no value to tune: one such word changes what the line says, and in a line of 7 words or more it stays under the 0.15 cap. Counts, not positions, but the numbers must come in the same order (5.19 is not 5.91). Numbers compare as spoken (12 is twelve, 3rd is third), `do not` matches `don't`, and one, two, four, eight and fourth match the words that sound the same. Checked 2026-12-16 on transcripts with one word changed by rule, no audio and no ASR: 22 own lines, 40 of 40 changed numbers, negations and names passed before and 0 after; held out, 98 transcript lines from the Minutes test fixtures, 136 of 147 passed before and 0 after; 0 of 292 unchanged, reformatted or plain-slip transcripts gained a flag. Not measured: how often ASR mishears a number or a negation in a good take, so a critical CHECK means listen, like every other. Numbers and negations are English lists and run with `--lang en` or no `--lang`; listed terms run in any language; character scoring (CJK) has none. Idea: the speech scoring of Minutes (MIT), which counts such phrases beside WER |
| wrong language (`wrong_lang_prob`) | whisper detects another language than `--lang` at 0.5 or more: WRONGLANG | starter value, uncalibrated; idea from the Ampixa hindi-leak-detector harvest |
| abstain (`asr_min_s`, `asr_min_logprob`) | clip under 1.0 s, or whisper mean log-prob under -1.0: UNSCORED | 1 s from the hindi-leak plan; -1.0 is whisper's own default log-prob cut |
| pace band (`--band`) | 20% from the line's median chars per voiced second | starter value, uncalibrated; only used without transcripts, needs 3 or more takes |
| length fit (`--tol`) | 10% of the target | starter value from one read-only lab run on 16 IndexTTS takes |
| splice seam | 6 dB jump, patch level within 1 dB | the phrase-jump value; arithmetic |

`words` normalises both sides the same way: lower case, no punctuation, a few abbreviations (Mr, Dr, St), and numbers as spoken: 3rd, 20%, $5.50, 2.5, 1987 and 2,500,000 match the usual readings of those digits (`tests/test_spoken_numbers.py`). Not matched: fifteen hundred for 1,500, 1950s, digits read one by one (911). CJK text scores per character. Never a verdict: WRONGLANG says what language whisper heard, not the accent; fine accent stays a native listener's call (references/design.md). WER depends on the ASR model and its text normalising, so compare caps only within one ASR. Short lines swing hard: one wrong word in a four-word line is 0.25. A skipped or repeated word moves pace, so a pace outlier means listen. Calibrate both on lab takes with known faults before trusting a drop. Ranking takes on similarity alone pulls other scores down (Llasa, arXiv 2502.04128), so gates come first and a person picks.

## Published scores

MOS is opinion of quality, CMOS a head-to-head with another system or a recording, SMOS similarity to a reference. Compare them only within one test. A high MOS says nothing about identity, and MCD and SDR need a recording of the same words, so they cannot score a new line.
