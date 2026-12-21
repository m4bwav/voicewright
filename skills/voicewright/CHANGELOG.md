# Changelog: voicewright

## 0.8.0 (2026-12-21)

- `words --transcribe --model cohere-nano`: Cohere Transcribe 2 Nano (CohereLabs, Apache-2.0, 450M), always on CPU, so the accuracy of `cohere` no longer needs a free GPU. Because: on the 0.7.0 clips and scorer, dev set WER 1.83% (10 of 547) against 3.66% for faster-whisper small and 1.46% for the 2.1B model; held-out LibriSpeech 1.40% (3 of 214) against 7.48% and 1.40%; 15 of 16 held-out TTS takes with 0 errors, and the broken one flagged. The 1.40% covers those 15 short read clips only, not the TTS takes: on the broken take the model repeats one word over 200 times. An independent rerun gave the same 3 and 16 errors. RTF 0.125 to 0.184 on CPU. The command on three clips took 11 s against 10 s for the default (16 s on the first run). It detects the language inside but does not report it, and gives no confidence, so faster-whisper small stays the default. Its card says short clips under 4 s need `--lang`, and mixed-language speech is much weaker than on the 2.1B model.
- `--model` names starting with "cohere" other than `cohere` and `cohere-nano` now exit 2. Before, any of them silently loaded the 2.1B model.

## 0.7.0 (2026-12-17)

- `words --transcribe --model cohere`: Cohere Transcribe 2.0 (CohereLabs, Apache-2.0, 2.1B) as an optional GPU backend; faster-whisper small on CPU stays the default. Because: on the same clips, scored with `words`' own normaliser, dev set (15 LibriSpeech dev-clean utterances, 16 Chatterbox takes) WER 1.46% against 3.66%; held-out set (15 other LibriSpeech utterances, 16 Qwen3 takes) LibriSpeech WER 1.40% against 7.48%; on clean TTS takes 0 errors against 2 in 212 words. RTF 0.067 to 0.137 on an RTX 5060 Ti against 0.27 to 0.52 on CPU, 4.1 GB VRAM peak. On a runaway-stutter take it writes every repeated word (WER 10.2, all `repeated`) where faster-whisper glued them into one token; both flag it. It gives no language probability or log-prob, so WRONGLANG and the low-confidence UNSCORED stay faster-whisper only; `--lang` outside its 14 languages exits 2. Needs torch and transformers 5.27+ (`use_kernels=False`, since the hub kernel needs triton, absent on Windows).

## 0.6.0 (2026-12-16)

- `words` and `takes`: critical words. A number, a negation or a term listed for the line (`critical` in the line list, `--critical`) that is not heard as often as written is CHECK in `words` and a drop in `takes`, even under the error cap; `--no-critical` turns it off. Because: one such word changes what the line says and costs under 0.15 WER in any line of seven words or more. On transcripts with one word changed by rule, 40 of 40 own lines and 136 of 147 held-out lines passed before and none after; none of 363 control transcripts gained a flag. No audio or ASR in that check, so how often ASR mishears such a word in a good take is open. Idea: the speech scoring of Minutes (MIT). An independent check with its own faults on 130 fixture lines agreed: 178 of 185 number and negation faults passed before, none after; 260 control transcripts kept their verdict. It found five small faults, fixed here: the possessive of a listed name ("Riley's") was not checked; `critical` given as one string was ignored, and as a non-list crashed (now exit 2); `--lang EN` or `en-US` turned the number and negation check off; "1,500" and "1500" did not match. Known limits: a digit and a differently spelled number ("3rd" and "third", "100" and "a hundred") are CHECK, ordinal words are not treated as numbers, and names are checked only when listed.

## 0.5.3 (2026-12-12)

- L-010 and design.md: when design candidates in one register collapse to one speaker, change engine before re-rolling. Because: Qwen3 VoiceDesign gave near-identical young female mezzo candidates across very different prompts in a casting pilot; VoxCPM2 design separated them.

## 0.5.2 (released 2026-12-05)

- The size budget counts only what an agent reads. The installed-folder KB row is now "readable markdown in skills/, KB" (.md and .txt under skills/, evals and fixtures excluded; green 75, yellow 125, 60 KB today). Raw installed size, tracked repository size and the largest file under skills/ are info rows: printed, never yellow, red only past an accident ceiling (installed 5 MB, repository 20 MB, any file under skills/ 1 MB). No skill content changed.

## 0.5.1 (released 2026-12-05)

Fixes in `vw.py say`. `--check` printed the input; it now prints the spoken output, then the notation found in the input, each overlap where two rules claim the same span (for example range '10-20' and number+unit '20 ms'), and what is left after the rewrite. A ratio like "1:10" no longer stays as a clock time: a:b is a time only when it is a valid h:mm with a cue (a word like "at" before it, am/pm or o'clock after it, or a leading zero) and no ratio word (ratio, scale, mix, aspect, odds, dilution) just before; everything else reads "1 to 10". Units agree with the number: singular only for exactly 1 (1, 1.0, 1.00), already spelled-out unit words are fixed both ways ("1 micrometers" to "1 micrometer", "0.2 micrometer" to "0.2 micrometers") with no double plurals; "1 mph" reads "1 mile per hour", "kgs" is a unit. Because: the held-out miss in 0.5.0 and review of the say output. Measured: 3 new tests, full suite green.

## 0.5.0 (released 2026-12-05)

New `vw.py say`: turns technical notation into speakable words for the engine's `say` field (big-O, ratios, multipliers and dimensions, about 60 units, ranges, versions, comparison signs, arrows, powers, percent, degrees), fills empty `say` fields in a line list, and `--check` lists notation left. New module `speakable.py`. Because: generate.md asked for hand-written `say` with no tool. Technique harvest 2026-12-05 of Aaryan1524/Visualize studio-voice.mjs (MIT; idea only, rules written fresh). Measured by output-text rules (no notation left): tuning set before 1/25, after 25/25; held out 13 strings before 1/13, after 12/13 (the miss: "1:10" kept as a clock time).

## 0.4.0 (released 2026-12-03)

New optional runner `engines/kitten_run.py`: CPU-only drafts on KittenTTS 2 nano (int8) or pico (`--model pico`, int4), preset voices, no cloning, resumable jobs.json like the other runners. engines.md gains a "CPU draft, no GPU" row. Because: voicewright named Kokoro for fast presets but had no runner and no route without a GPU. Technique harvest 2026-12-03 of KittenML/KittenTTS (Apache-2.0 code and weights; runner written fresh). Measured on a 24-thread CPU against Kokoro int8 ONNX, faster-whisper small.en: two tuning lines RTF nano 0.0445, pico 0.0284, Kokoro 0.1329, WER 0.0769 for all three; held out line RTF nano 0.0387, Kokoro 0.1292, WER 0.1667 for both (number written as digits). Download nano 29 MB, pico 13 MB, Kokoro 121 MB. Not listened to yet.

## 0.3.0 (released 2026-11-28)

`words --transcribe` runs faster-whisper itself (optional dependency, lazy import, `--model small`, `setup --asr`); `--asr transcripts.json` still works and may hold dicts with language and log-prob. Both sides are normalised (numbers and a few abbreviations spelled out); CJK text scores CER automatically. Each row lists skipped, inserted, repeated and substituted words. New statuses: WRONGLANG (`--lang` given, whisper hears another language at probability 0.5 or more) and UNSCORED (under 1 s, or mean log-prob under -1.0). The default `words` cap is now `wer_warn` 0.15 (was 0.05; `takes` keeps 0.05). generate.md runs the command instead of a hand diff. engines.md lists sanoTTS under real time. Because: technique harvest 2026-11-28 of Ampixa open-tts-leaderboard (Apache-2.0, ideas and settings), Ampixa hindi-leak-detector (no licence, ideas only, nothing copied) and Ampixa sanoTTS (measured pip 0.5.8). Held out: a clean SAPI line gave WER 0.000 PASS, the same line cut at 2.2 s WER 0.364 CHECK with "every night at nine" skipped (faster-whisper base, CPU, 3.4 s for both).

## 0.2.1 (released 2026-11-28)

RESEARCH.md: two methods held for later, clause-segmented streaming TTS for a live voice and per-articulator lip sync (pointer to threewright). Because: technique harvest of blender-game-skills (MIT), note verdicts; no route changes.

## 0.2.0 (released 2026-11-27)

Three new commands from a paper harvest. `words`: WER or CER per clip against the script from a transcripts.json any ASR wrote, with substitutions, deletions and insertions, seconds per word, PASS or CHECK (Seed-TTS arXiv 2406.02430, VALL-E 2301.02111). `takes`: groups takes by `<voice>_<id>_t<take>`, drops hard measure faults, takes over the error cap or (without transcripts) pace outliers, and takes off a target length (`--target-s`, `--targets`), then ranks the rest by speaker similarity and keeps two; its JSON feeds `review --takes` (Llasa 2502.04128, IndexTTS2 2506.21619, E2 TTS 2406.18009, F5-TTS 2410.06885). `splice`: patches a span of a take at quiet frames with a crossfade and level match, and reports seam jumps (Voicebox 2306.15687). Because: nothing caught skipped or repeated words, ranked takes or fixed one phrase. Caps are starter values in thresholds.md; a person still picks.

## 0.1.11 (released 2026-11-20)

`voxmel_run.py` defaults to 8 steps, not 4; a job's `steps` still overrides. The docstring and engines.md now say what a step is: a guided Euler step on the GRPO model, not a distilled student (arXiv:2611.20254), so few steps can run away. Because: a 2026-11-20 GPU test, 3 voices x 10 lines, same seeds, at 4 / 8 / 32 steps gave WER 38.0% / 2.6% / 1.0% (at 4 steps mostly one runaway stutter clip, 3.9% without it), speaker similarity 0.874 / 0.893 / 0.896 and RTF 1.09 / 1.22 / 2.05. 8 steps buys nearly all of 32's accuracy for 12% more time than 4.

## 0.1.10 (released 2026-11-20)

From Linklater, Freeing the Natural Voice (2006): split `say` by thought with breath points at thought changes; mark turns (but, if, though) and say what shifts there; tactic and why-these-words in direction; named take faults (sing-song, head monotone, strained, thin, flat-rich bass, nasal, generalised, held pitch) with retry moves; a same-dynamics run in a scene is a fault; five background facts before traits. Because: the book's text checklist and fault patterns give direction and listening words. Body-training book, unverified on engines: guidance only, no script check or threshold.

## 0.1.9 (released 2026-11-17)

design.md gains two optional sheet axes, `energy` (gentle or sharp) and `colour` (light to dark), and a line to keep a cloned voice's quirks and pitch unless asked. Because: Sadolin, Complete Vocal Technique (2012), speech and sound-colour chapters (PDF p. 153-159). Book rule, unverified on engines; no anatomy or exercise content carried.

## 0.1.8 (released 2026-11-17)

`voxcpm2.py` passes the reference transcript (`ref_text`) as `prompt_text` when a clone job has one. Because: in a 2026-11-17 GPU test speaker similarity rose 0.734 to 0.822 at RTF about 1.2 instead of 1.03. New optional engine `engines/voxmel_run.py` (VoxMel-0.6B, 4 steps) runs an existing VoxMel install named by `VOXMEL_HOME`; nothing vendored. It measured similarity 0.894, RTF about 1.0, 3.7 GB VRAM, but speaks only English and Chinese and its training data is CC BY-NC, so personal projects only. VoxCPM2 stays the default until the takes are heard.

## 0.1.7 (released 2026-11-14)

From Tannen, Conversational Style: an optional style block on the sheet (`turn_gap`, `overlap`, `silence`, `irony`) kept apart from timbre, with a warning that style is not accent; alike voices also separate by gap, rate, pitch range and loudness; dialogue gaps start from `turn_gap`, back-channels lie under the speaker, cooperative overlap and takeover are joined differently; three more retry moves. Because: the book shows timing and overlap carry character as much as voice quality. Book rules, unverified on engines.

## 0.1.6 (released 2026-11-07)

From Sueur, Sound Analysis and Synthesis with R: `measure` reports `formants_hz` (LPC, no pass mark), and thresholds.md says spectral numbers compare only at the same settings and why aligned scores need the same words.

## 0.1.5 (released 2026-11-06)

Sfxwright, when installed: Hand sound effects to sfxwright when present and read its sounds.json; this plugin's own steps stay as the fallback.

## 0.1.4 (released 2026-11-06)

From two books, Alburger and Tan: direction by event, listener and thought; writing `say` for the ear; timing in the join; retry notes; text normalising; a first test by fault; `rhythm` and `key_line` on the sheet; published scores explained. All untested on current engines and marked so. No threshold changed.

## 0.1.3 (released 2026-11-06)

Batch runners for IndexTTS-2.5 and Ming-3.0 tiny. Five-engine listen: VoxCPM2 stays first for cloning; neither new engine won a voice. Windows and RTX 50 install notes for both.

## 0.1.2 (released 2026-11-06)

`vw.py --version` printed 0.1.0 in 0.1.1; fixed, with a test that keeps it level with the manifests. Thresholds cite VIPBench: the 41% clone figure sits beside 31% for real pairs. Engines warn off Hume Octave and EVI. Eval cases now in the shape `worth --ab` grades, with `evals/build_fixtures.py`; worth verdict KEEP.

## 0.1.1 (released 2026-11-05)

VoxCPM2 confirmed first for cloning after a pilot scene listen. Denoise note records one test on clean takes: no audible difference. SKILL.md names all three batch runners. Eval grader accepts a bible in any folder.

## 0.1.0 (released 2026-11-05)

Evals found and fixed: a soundalike trigger miss, type words in prompt files, no route for a stock preset. VoxCPM2 first for cloning, provisional. Python 3.9 fix.

Blind listen: traits and plain briefs tied 2 to 2, so the design step now renders both and no longer claims traits win. A 0.350 line was heard as the same person, so a low score on a generated line means listen. `line` warns on pitch creep and on words per second. Pilot scene cleared as a sample.

## First build (2026-11-04)

First version: workflow skill, voice bible schema 1 with migration from cinewright, `vw.py` checks, Qwen3-TTS runner. From the survey in `ai-docs/research/` and the `ai-voice` beat.
