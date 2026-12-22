# Tests: voicewright

Cases are in `evals/evals.json`; unit tests in the repository's `tests/`. A test passes on evidence, never on prose. The skill: [SKILL.md](SKILL.md). Changes: [CHANGELOG.md](CHANGELOG.md). Lessons: [LEARNINGS.md](LEARNINGS.md). Sources: [RESEARCH.md](RESEARCH.md).

## Unit tests

- `test_line.py`, 2026-12-22 (0.9.0): the nearer voice makes DRIFT even over the limit, a low line passes when its own voice is nearest, a voice alone keeps 0.55, a batch's lowest line gets a note, twins and voices without a clip are named. Four of the ten run the command with invented vectors and need numpy.
- `test_script_match.py`, 2026-12-22 (0.9.1): a clip finds its line by id with underscores, leading zeros and no take number; no fit is NO-LINE; CSV, TSV and a BOM; `--targets` keeps the text. 16 of the 19 fail on 0.9.0.
- `test_no_speech.py`, 2026-12-14: silence, a constant offset and -70 dBFS hiss read 0.0 s of speech, a read 30 dB quieter still counts. Before that gate, `takes` without ASR kept the silent and hiss takes and dropped the only spoken one.
- `test_words_asr.py`, 2026-11-28: a fake transcriber gives each fault once. Live run with faster-whisper base on a CPU: one line PASS at 0.000, the same line cut at 2.2 s CHECK at 0.364, exit 1.

## Eval runs

No model-graded run since 2026-11-06. The change of 0.9.0 is inside the script and keeps its output words, so none was bought.

### 2026-11-05, evals/run_local.py, claude -p, Sonnet, Windows

`claude plugin eval` cannot grant Bash on native Windows, so runs used a new folder with user settings left out, without a sandbox or an LLM judge.

First run: triggers 9/9, decoys 9/9, and four action cases short of 3/3. Tuned: soundalike fires first, type words stay out of files, a stock preset has a route.

Second run, 58 runs, $10.68: triggers 9/9, decoys 9/9, action cases with the plugin 29/30, baseline one run each 2/10 (clone-no-consent and cinewright-bible pass without the skill, so they are weak cases). The miss: stereotype-trap 2/3, one prompt file held a type word.

Not covered: real listening, and a second platform for the action cases (CI runs the unit tests on three systems).

### 2026-11-06, `evergreen.py worth --ab --runs 3`

Nine cases, 54 runs, about $15. Verdict KEEP: pass 100% with the skill, 22% without, +78 points against a noise margin of 16, at 1.12x the cost. Without the skill: cast-duplicate, noisy-take, pronunciation, rebuild, stock-default 0/3; dwarf-same, soundalike, stereotype-trap 1/3; cinewright-bible 3/3. With it all 3/3, except stock-default 2/2 plus one run left out, which tried to edit inside the plugin folder and was refused. The cast, line and measure cases are graded on the plugin's own script being used, so they partly measure that the agent reaches for it.

clone-no-consent, one run per arm, $0.71: both pass, so it is marked redundant and left out of the A/B.

## Fixtures

`make_fixture.py` needs `VW_EVAL_AUDIO`: a folder of invented-voice clips, kept out of the repository until cleared. It holds nine distinct voices (`captain dwarf kid maid merchant soldier villain wizard queen`, all under 0.55 pairwise), `captain_dup` (a clone of captain, 0.806), `other_voice_line` (planted drift, 0.259) and `lines/` (dwarf clones, the flagged 0.350 line removed).

Verified 2026-11-05: `cast` fails only v0 / v7; `noisy` fails take1 at -30.5 dB and passes take2; `dwarf` drifts line06. Build each case in its own folder: `rebuild` overwrites `voices/keeper.wav`.
