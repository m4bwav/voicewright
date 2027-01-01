# Changelog: voicewright

The skill: [SKILL.md](SKILL.md). Lessons: [LEARNINGS.md](LEARNINGS.md). Test runs: [TESTS.md](TESTS.md). Sources: [RESEARCH.md](RESEARCH.md). Versions 0.1.0 to 0.5.3: repository `ai-docs/notes/changelog-0.1-to-0.5.md`.

## 0.9.5 (2027-01-01)

- references/finish.md: how loud the shared room tone has to be, and how to find the line that stands out of it. Because: the range there (-50 to -60 dB) was lightly sourced, and its lower end leaves a line standing out in 10 of 17 sets of generated lines. The idea that the background of neighbouring lines has to match, lows included, is from John Purcell, Dialogue Editing for Motion Pictures, 2007, ch. 1 and 9 (p. 3, 102); the numbers are ours. Not built: a check that compares neighbouring lines. Steps over 6 dB stood at a fifth to a third of the joins before any bed was laid, so it would fire on every ordinary set.

## 0.9.4 (2026-12-25)

- `engines/kitten_run.py` stops with the number of the job when a text or an output name is missing, before the model loads. Because: KittenTTS makes a wav from an empty text, so a hole in a script came out as a finished line.

## 0.9.3 (2026-12-23)

- `vw.py` gives ffmpeg no standard input. Because: ffmpeg reads key presses from the input it inherits. In a shell loop such as `while read f; do ... "$f"; done` it took file names out of the list (of five names two were left), and a `q` in there ended a file early with exit code 0; a clip was read for 506 of its 1,200 seconds, so its checks spoke about a part of it.

## 0.9.2 (2026-12-23)

- `words` and `takes`: a number written in digits matches the same number spoken (3rd, $20, 2.5, 1987, 2,500,000, up to 999 trillion). Because: transcribers write digits, so a take that read "third" or "nineteen eighty-seven" correctly got a CHECK in `words` and was dropped by `takes`. Words are never rewritten, so a lost "and" is still an error.
- The numbers of a line must also come in the same order. Before, only their words were counted, so 4185 heard as 1485 passed.
- The point of a decimal belongs to the number: 3.14 heard as "three one four" is a critical error. Only a number that can be a time or a price may be read without it.
- references/generate.md: a ratio like 1:10 is spoken as "1 to 10" since 0.5.1; the page still said that it stays.

## 0.9.1 (2026-12-22)

- `words` and `takes` score a clip against its own script line or against none. A clip whose name fits no id is `NO-LINE` (exit 1) in `words` and dropped by `takes`. Because: such a clip was scored against the line at the same position, so correct reads failed whenever the voice or the id held an underscore (`old_keeper_02_t1`, or `keeper_02` as the id). An id 1 in the script now fits 01 in a file name.
- Line lists may be CSV or TSV, as references/generate.md always said (`critical` takes several terms, split by a semicolon). Because: a CSV was read as plain text, header row included, and every clip was scored against the wrong words.
- `takes --targets` keeps the script's text. Because: it replaced the whole line, so takes with wrong words were kept.
- `say --check` shows the notation it means ("O(n log n)", "26x"), where it printed "O(" and "6x".

Found while running the wiki's examples against 0.9.0.

## 0.9.0 (2026-12-22)

- `vw.py line` asks which voice of the bible is nearest before it looks at a limit. DRIFT now means that another voice is nearer, or that the line is under 0.45; a voice alone in its bible keeps 0.55. The output names the nearer voice and every voice it could not compare. Because: on 1,089 clips of 26 real speakers the 0.55 limit flagged 2.7% of good lines, now 0.5%, and swapped voices slip through in under 0.01% instead of 0.1%; of 100 good generated clips 5 were flagged, now none. The price: a voice that is not in the bible slips through in 1% of lines instead of 0.1%.
- The batch bar (mean minus 2 SD) prints `LISTEN:LOW` and no longer makes DRIFT or exit 1. Because: every batch has a lowest line. It failed 47% of good batches of 10 and 87% of 30; now 4% and 11%.
- references/thresholds.md: the identity table is measured on all clips of the set. The first one, from four clips a speaker, said that no same-speaker pair falls under 0.55; it is 2.7%, and 15% for lines under 2 s. README corrected.
- references/engines.md: engines, model names and licences checked again. Hume's speech API is retired. Higgs TTS 3 is non-commercial apart from a creator grant, not free for a credit. ElevenLabs design and conversion have new models that a call must name. ZONOS3-Mini is the next engine to test.
- references/rights.md: ad disclosure in California and New York, the EU marking duty for makers of voice models, where the NO FAKES Act stands.
- An installed copy no longer carries the changelog of versions up to 0.5.3.
- `engines/indextts25.py`: job keys `target_s`, `duration_factor`, `emo_ref`, `emo_vector` and `emo_alpha`; jobs are checked before the model loads, and a stopped run leaves no half-finished take. Because: the engine recommended for acted emotion could not be given an emotion, and generate.md credited the length control to IndexTTS-2, whose release does not have it (https://github.com/index-tts/index-tts). Measured on a stand-in without the model: 2 of 23 held-out lines within 10% of a target length before, 23 after. Nobody has listened to it yet.

## 0.8.0 (2026-12-21)

- `words --transcribe --model cohere-nano`: Cohere Transcribe 2 Nano (CohereLabs, Apache-2.0, 450M), always on CPU, so the accuracy of `cohere` no longer needs a free GPU. Because: on the 0.7.0 clips and scorer, dev set WER 1.83% (10 of 547) against 3.66% for faster-whisper small and 1.46% for the 2.1B model; held-out LibriSpeech 1.40% (3 of 214) against 7.48% and 1.40%; 15 of 16 held-out TTS takes with 0 errors, and the broken one flagged. The 1.40% covers those 15 short read clips only, not the TTS takes: on the broken take the model repeats one word over 200 times. An independent rerun gave the same 3 and 16 errors. RTF 0.125 to 0.184 on CPU. The command on three clips took 11 s against 10 s for the default (16 s on the first run). It detects the language inside but does not report it, and gives no confidence, so faster-whisper small stays the default. Its card says short clips under 4 s need `--lang`, and mixed-language speech is much weaker than on the 2.1B model.
- `--model` names starting with "cohere" other than `cohere` and `cohere-nano` now exit 2. Before, any of them silently loaded the 2.1B model.

## 0.7.0 (2026-12-17)

- `words --transcribe --model cohere`: Cohere Transcribe 2.0 (CohereLabs, Apache-2.0, 2.1B) as an optional GPU backend; faster-whisper small on CPU stays the default. Because: on the same clips, scored with `words`' own normaliser, dev set (15 LibriSpeech dev-clean utterances, 16 Chatterbox takes) WER 1.46% against 3.66%; held-out set (15 other LibriSpeech utterances, 16 Qwen3 takes) LibriSpeech WER 1.40% against 7.48%; on clean TTS takes 0 errors against 2 in 212 words. RTF 0.067 to 0.137 on an RTX 5060 Ti against 0.27 to 0.52 on CPU, 4.1 GB VRAM peak. On a runaway-stutter take it writes every repeated word (WER 10.2, all `repeated`) where faster-whisper glued them into one token; both flag it. It gives no language probability or log-prob, so WRONGLANG and the low-confidence UNSCORED stay faster-whisper only; `--lang` outside its 14 languages exits 2. Needs torch and transformers 5.27+ (`use_kernels=False`, since the hub kernel needs triton, absent on Windows).
- No-speech gate: silence, DC offset and low hiss fail and never reach ASR. `measure`, `words` and `takes` count seconds of 50 ms frames above -50 dBFS RMS once the DC offset is removed, and under 0.2 s is a hard fault. `words` scores the clip WER 1.0 (CHECK) without running speech recognition and reports any transcript as ignored. Because: the relative 30 dB frame rule read silence, an offset and hiss as speech, so `takes` without speech recognition kept silent takes over the spoken one.

## 0.6.0 (2026-12-16)

- `words` and `takes`: critical words. A number, a negation or a term listed for the line (`critical` in the line list, `--critical`) that is not heard as often as written is CHECK in `words` and a drop in `takes`, even under the error cap; `--no-critical` turns it off. Because: one such word changes what the line says and costs under 0.15 WER in any line of seven words or more. On transcripts with one word changed by rule, 40 of 40 own lines and 136 of 147 held-out lines passed before and none after; none of 363 control transcripts gained a flag. No audio or ASR in that check, so how often ASR mishears such a word in a good take is open. Idea: the speech scoring of Minutes (MIT). An independent check with its own faults on 130 fixture lines agreed: 178 of 185 number and negation faults passed before, none after; 260 control transcripts kept their verdict. It found five small faults, fixed here: the possessive of a listed name ("Riley's") was not checked; `critical` given as one string was ignored, and as a non-list crashed (now exit 2); `--lang EN` or `en-US` turned the number and negation check off; "1,500" and "1500" did not match. Known limits: a digit and a differently spelled number ("3rd" and "third", "100" and "a hundred") are CHECK, ordinal words are not treated as numbers, and names are checked only when listed.
