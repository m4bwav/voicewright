# Learnings: voicewright

Procedural lessons for [SKILL.md](SKILL.md). Trigger and Hypothesis are required. Format: [MAINTENANCE.md](MAINTENANCE.md). Sources: [RESEARCH.md](RESEARCH.md). Changes: [CHANGELOG.md](CHANGELOG.md). Test runs: [TESTS.md](TESTS.md).

## Active

### L-016 · 2026-12-24 · `join-before-done`: a story was joined before its last pieces existed
- Trigger: pieces were joined while the batch still ran. One 97 s story came out at 59 s and another lost its last paragraph; the join script only looked for gaps in the numbers
- Hypothesis: a batch renders in order, so the pieces so far always look complete
- Rule: take the list of pieces from the job file, not from the folder, and check the joined clip against its whole text
- Evidence: both clips were found by comparing a transcript with the script (167 of 273 words heard in one)
- Scope: skill
- Status: new · helpful 0 · harmful 0 · last_confirmed 2026-12-24

### L-015 · 2026-12-23 · `one-sound-from-a-swear-word`: "city" was heard as "shitty"
- Trigger: a listener heard it in a finished VoxCPM2 narration. Speech-to-text wrote "city", and the hiss measured as a normal "s"
- Hypothesis: a transcriber picks the likely word, so it repairs exactly this kind of slip
- Rule: render such a line with several seeds, cut the phrase out of each, and let a person pick. Keep the pieces of finished clips, so that only one line has to be made again
- Evidence: the listener's report, and their pick from several takes, 2026-12-23
- Scope: skill
- Status: new · helpful 1 · harmful 0 · last_confirmed 2026-12-23

### L-014 · 2026-12-24 · `plain-name-first`: hyphenated respellings broke names the engine could already say
- Trigger: a listener questioned a place name. VoxCPM2 read "Duh-mah-puh-liss" as "Duma-palis", "Ann-iss-tun" as "Annis-toon" and "Duh-kay-ter" as "duke hater"
- Hypothesis: the engine reads each hyphenated part as a word of its own, so the stress is lost
- Rule: render the normal spelling first. If it is wrong, respell as one word, and render both
- Evidence: plain Demopolis, Anniston and Decatur came out right, and so did the one-word "Duhlonnega", whose hyphenated form broke up. By transcript, one voice. A risk, not a law: 19 other hyphenated names in 33 clips showed no clear fault in a transcript. `words` passed all four bad Demopolis and Anniston takes; with the names as `critical` it flagged all four, and also two good takes that it spelled "Aniston"
- Scope: skill
- Status: new · helpful 1 · harmful 0 · last_confirmed 2026-12-24

### L-013 · 2026-12-22 · `no-line-beats-the-next-line`: a guess by position hid a naming mismatch
- Trigger: running the wiki examples, `words` failed a correct read of line 01 with the words of line 02; the script's id was `keeper_01`, the file's was read as `01`
- Hypothesis: the fallback for scripts without ids also ran when ids were there and did not fit, so a wrong name looked like a bad read
- Rule: when a lookup by id misses, say so; use a positional guess only when the data has no ids at all. Try every documented input format with a known-good example, not only the one the tests use
- Evidence: `tests/test_script_match.py`, 16 of 19 fail on 0.9.0
- Scope: skill
- Status: new · helpful 0 · harmful 0 · last_confirmed 2026-12-22

### L-012 · 2026-12-22 · `calibrate-on-every-clip`: four clips a speaker hid the short lines
- Trigger: thresholds.md said no same-speaker pair falls under 0.55; that was 156 pairs from four clips a speaker. All 1,089 clips of the same set give 2.7%, and 15% for lines under 2 s
- Hypothesis: a few long clips a speaker leave out the short and odd ones that a game script is full of
- Rule: calibrate on every clip of a set and split the error by clip length before quoting a rate
- Evidence: the identity table in references/thresholds.md; R-20261222-3
- Scope: skill
- Status: new · helpful 0 · harmful 0 · last_confirmed 2026-12-22

### L-011 · 2026-12-22 · `nearest-before-limit`: ask which voice is nearest, then look at a limit
- Trigger: at a fixed 0.55, `line` flagged 5 of 100 good generated clips and let 2 of 300 swapped voices pass; its batch bar failed 47% of good batches of 10
- Hypothesis: engine, length and mood move a line's score against every voice alike, so a limit judges the clip while the order of the voices stays; and every batch has a lowest line
- Rule: compare with the other known voices first, keep a low limit for voices outside the set, and let a batch outlier print a note, never a verdict
- Evidence: references/thresholds.md; `tests/test_line.py`; R-20261222-3
- Scope: skill
- Status: new · helpful 1 · harmful 0 · last_confirmed 2026-12-22

### L-010 · 2026-11-15 · `qwen-mezzo-collapse`: Qwen3 VoiceDesign gave one young mezzo for every prompt
- Trigger: a casting pilot asked Qwen3-TTS VoiceDesign for young female mezzo candidates with very different trait prompts; the candidates came out as near-identical speakers, and re-rolls did not separate them
- Hypothesis: the design model has a narrow prior in that register, so prompt changes move delivery, not identity
- Rule: when design candidates in one register collapse on an engine, switch engine (VoxCPM2 design separated them) instead of re-rolling prompts or seeds; prove the spread with `VW cast`
- Evidence: CHANGELOG 0.5.3 (repository `ai-docs/notes/changelog-0.1-to-0.5.md`)
- Scope: skill
- Status: new · helpful 1 · harmful 0 · last_confirmed 2026-11-27

### L-009 · 2026-11-27 · `loudness-soft-limit`: peak scaling left clips 8 dB quiet
- Trigger: candidate clips for a listening page, level-matched by peak scaling; some stayed up to 8 dB quieter than the rest
- Hypothesis: one transient sets the peak, so scaling to a common peak leaves the body of a spiky clip quiet
- Rule: match loudness (RMS or LUFS) and catch peaks with a tanh soft limiter, not peak scaling, before putting clips side by side
- Evidence: the 8 dB in the trigger, measured on those clips
- Scope: skill
- Status: new · helpful 0 · harmful 0 · last_confirmed 2026-11-27

### L-008 · 2026-11-27 · `library-check-per-clip`: several clips at once gave a false FAIL
- Trigger: `VW library` with several clips reported 0.567 against a locked narrator; each clip alone scored at most 0.408
- Hypothesis: the pooled clips form one blended embedding that matches neither speaker
- Rule: run `VW library --against voices.json` one clip at a time before re-rolling a candidate
- Evidence: the two scores in the trigger, same clips and same bible
- Scope: skill
- Status: new · helpful 0 · harmful 0 · last_confirmed 2026-11-27

### L-007 · 2026-11-27 · `voxcpm2-ignores-cuda-hide`: VoxCPM2 ran on the GPU anyway
- Trigger: VoxCPM2 on Windows with CUDA_VISIBLE_DEVICES="" still picked cuda
- Hypothesis: the env var is read after torch has seen the devices, or an empty string is not treated as "none" on Windows
- Rule: for a CPU run, set `torch.cuda.is_available = lambda: False` in a small wrapper before it starts the engine script (`runpy`), not CUDA_VISIBLE_DEVICES=""
- Evidence: the run in the trigger; with the wrapper the same script ran on the CPU
- Scope: environment
- Status: new · helpful 0 · harmful 0 · last_confirmed 2026-11-27

### L-006 · 2026-11-29 · `respell-short-names`: "Abi" was read as "Obi"
- Trigger: Qwen3 VoiceDesign read "Happy birthday, Abi!" with a long O; the user heard it and asked for a short a
- Hypothesis: short or rare names have no fixed reading, so the model guesses the vowel
- Rule: when a name reads wrong in its normal spelling (L-014), write it as it should sound ("Abby") in the TTS text only; keep the true spelling on screen; ask the listener to check the name first
- Evidence: the listener's correction, 2026-11-29
- Scope: skill
- Status: new · helpful 0 · harmful 0 · last_confirmed 2026-11-29

### L-005 · 2026-11-29 · `engine-own-venv`: each engine has its own Python
- Trigger: `qwen_tts` was missing from the system Python and from ComfyUI's; four calls to find the right one
- Hypothesis: each engine lives in its own environment, and nothing said where
- Rule: give every engine its own venv and write its Python path and model cache into the user's or project's environment notes; look there before searching
- Evidence: the four calls in the trigger
- Scope: environment
- Status: new · helpful 0 · harmful 0 · last_confirmed 2026-12-22

### L-004 · 2026-11-20 · `voxmel-4-steps-runaway`: 4 steps let a clip run away
- Trigger: 30 VoxMel lines at 4 / 8 / 32 steps, same seeds: WER 38.0% / 2.6% / 1.0%; at 4 steps one clip became a long stutter
- Hypothesis: the steps are guided Euler steps on the GRPO model, not a distilled few-step student (arXiv:2611.20254), so 4 is under-sampled
- Rule: default 8 steps; 4 only for drafts that will be heard; check WER, not just similarity, when changing steps (similarity barely moved, 0.874 to 0.893)
- Evidence: 90 clips, WER by faster-whisper; the VoxMel row in references/engines.md
- Scope: skill
- Status: new · helpful 0 · harmful 0 · last_confirmed 2026-11-20

### L-002 · 2026-11-04 · `traits-tie-briefs`: trait prompts did not win by ear
- Trigger: blind listen, four briefs: traits won maid and villain, plain brief won dwarf and young woman
- Hypothesis: on Qwen3 either prompt style can land near a stock voice; one take per condition is thin
- Rule: render both styles and let the ear choose; make no claim that traits are better
- Evidence: repository `ai-docs/research/2026-11-04-lab.md`
- Scope: skill
- Status: new · helpful 0 · harmful 0 · last_confirmed 2026-11-04

### L-003 · 2026-11-04 · `low-score-same-person`: 0.350 was heard as one person
- Trigger: dwarf clone line 4 scored 0.350 at +11.6 semitones; the listener heard all six as one person
- Hypothesis: CAM++ is thrown by pitch and pace on generated lines, so it can over-flag them
- Rule: DRIFT on a generated line means listen, not reject; since 0.9.0 another voice must be nearer or the score under 0.45
- Evidence: repository `ai-docs/research/2026-11-04-lab.md`
- Scope: skill
- Status: new · helpful 0 · harmful 0 · last_confirmed 2026-11-04

### L-001 · 2026-11-04 · `tone-on-the-join`: steady tones show on long audio only
- Trigger: inherited from cinewright-voice L-004: Qwen3 clones carried a tone near 1085 Hz that summed on the joined track
- Hypothesis: a codec artefact constant across takes
- Rule: measure tones on the join, with 1 Hz bins against a median baseline; notch 30 Hz wide at -12 dB
- Evidence: cinewright-voice:L-004; used again 2026-10-10
- Scope: skill
- Status: new · helpful 1 · harmful 0 · last_confirmed 2026-10-10
