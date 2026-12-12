# Learnings: voicewright

Procedural lessons for SKILL.md. Trigger and Hypothesis are required. Format: MAINTENANCE.md.

## Active

### L-010 · 2026-11-15 · `qwen-mezzo-collapse`: Qwen3 VoiceDesign gave one young mezzo for every prompt
- Trigger: a casting pilot asked Qwen3-TTS VoiceDesign for young female mezzo candidates with very different trait prompts; the candidates came out as near-identical speakers, and re-rolls did not separate them
- Hypothesis: the design model has a narrow prior in that register, so prompt changes move delivery, not identity
- Rule: when design candidates in one register collapse on an engine, switch engine (VoxCPM2 design separated them) instead of re-rolling prompts or seeds; prove the spread with `VW cast`
- Scope: skill
- Status: new · helpful 1 · harmful 0 · last_confirmed 2026-11-27

### L-009 · 2026-11-27 · `loudness-soft-limit`: peak scaling left clips 8 dB quiet
- Trigger: voice-library candidate pages, level-matched by peak scaling; some clips stayed up to 8 dB quieter than the rest
- Hypothesis: one transient sets the peak, so scaling to a common peak leaves the body of a spiky clip quiet
- Rule: match loudness (RMS or LUFS) and catch peaks with a tanh soft limiter, not peak scaling, before putting clips side by side
- Scope: skill
- Status: new · helpful 0 · harmful 0 · last_confirmed 2026-11-27

### L-008 · 2026-11-27 · `library-check-per-clip`: several clips at once gave a false FAIL
- Trigger: `VW library` with several clips reported 0.567 vs zann_narrator; each clip alone scored at most 0.408
- Hypothesis: the pooled clips form one blended embedding that matches neither speaker
- Rule: run `VW library --against voices.json` one clip at a time before re-rolling a candidate
- Scope: skill
- Status: new · helpful 0 · harmful 0 · last_confirmed 2026-11-27

### L-007 · 2026-11-27 · `voxcpm2-ignores-cuda-hide`: VoxCPM2 ran on the GPU anyway
- Trigger: VoxCPM2 on Windows with CUDA_VISIBLE_DEVICES="" still picked cuda
- Hypothesis: the env var is read after torch has seen the devices, or an empty string is not treated as "none" on Windows
- Rule: for a CPU run, hide CUDA from torch in a wrapper before import (voice-library tools/cpu_run.py), not with CUDA_VISIBLE_DEVICES=""
- Scope: environment
- Status: new · helpful 0 · harmful 0 · last_confirmed 2026-11-27

### L-006 · 2026-11-29 · `respell-short-names`: "Abi" was read as "Obi"
- Trigger: Qwen3 VoiceDesign read "Happy birthday, Abi!" with a long O; the user heard it and asked for a short a
- Hypothesis: short or rare names have no fixed reading, so the model guesses the vowel
- Rule: for names, write the line as it should sound ("Abby", "Ab-ee") in the TTS text only; keep the true spelling on screen; ask the listener to check the name first
- Scope: skill
- Status: new · helpful 0 · harmful 0 · last_confirmed 2026-11-29

### L-005 · 2026-11-29 · `engine-venvs-on-d-ai`: engine Pythons live in D:/AI/voice-engines
- Trigger: qwen_tts was missing from system Python and D:/ComfyUI/.venv; four calls to find it
- Hypothesis: each engine has its own venv, not named in the skill
- Rule: on Mark's PC run engines with D:/AI/voice-engines/<engine>/.venv/Scripts/python.exe and HF_HOME=D:/AI/voice-engines/hf (qwen3, chatterbox, index-tts, voxcpm, Ming-3.0-tts); qwen3 --device cuda: 4 s line in 6-29 s
- Scope: environment
- Status: new · helpful 0 · harmful 0 · last_confirmed 2026-11-29

### L-004 · 2026-11-20 · `voxmel-4-steps-runaway`: 4 steps let a clip run away
- Trigger: 30 VoxMel lines at 4 / 8 / 32 steps, same seeds: WER 38.0% / 2.6% / 1.0%; at 4 steps one clip became a long stutter
- Hypothesis: the steps are guided Euler steps on the GRPO model, not a distilled few-step student (arXiv:2611.20254), so 4 is under-sampled
- Rule: default 8 steps; 4 only for drafts that will be heard; check WER, not just similarity, when changing steps (similarity barely moved, 0.874 to 0.893)
- Scope: skill
- Status: new · helpful 0 · harmful 0 · last_confirmed 2026-11-20

### L-002 · 2026-11-04 · `traits-tie-briefs`: trait prompts did not win by ear
- Trigger: blind listen, four briefs: traits won maid and villain, plain brief won dwarf and young woman
- Hypothesis: on Qwen3 either prompt style can land near a stock voice; one take per condition is thin
- Rule: render both styles and let the ear choose; make no claim that traits are better
- Scope: skill
- Status: new · helpful 0 · harmful 0 · last_confirmed 2026-11-04

### L-003 · 2026-11-04 · `low-score-same-person`: 0.350 was heard as one person
- Trigger: dwarf clone line 4 scored 0.350 at +11.6 semitones; the listener heard all six as one person
- Hypothesis: CAM++ is thrown by pitch and pace on generated lines, so it can over-flag them
- Rule: DRIFT on a generated line means listen, not reject; the floor stays until more listening
- Scope: skill
- Status: new · helpful 0 · harmful 0 · last_confirmed 2026-11-04

### L-001 · 2026-11-04 · `tone-on-the-join`: steady tones show on long audio only
- Trigger: inherited from cinewright-voice L-004: Qwen3 clones carried a tone near 1085 Hz that summed on the joined track
- Hypothesis: a codec artefact constant across takes
- Rule: measure tones on the join, with 1 Hz bins against a median baseline; notch 30 Hz wide at -12 dB
- Scope: skill
- Status: new · helpful 1 · harmful 0 · last_confirmed 2026-10-10
