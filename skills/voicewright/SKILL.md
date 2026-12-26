---
name: voicewright
description: "Make original, consistent, high-quality voices and keep them: a voice sheet in acoustic traits, truly different candidates for a blind listen, a versioned voice bible anyone can rebuild from disk, lines per script or dialogue file, and measured checks for a cast that collapses into a few voices, reuse across projects, drift between takes, artifacts and flat reads. Use whenever a game, film, narration, audiobook or kids' story needs a voice or a cast: 'design a voice', 'voice these NPCs', 'keep this voice the same', 'these voices all sound alike', 'it sounds metallic', 'which TTS should I use', 'clone this voice'. Also first, before writing anything, for any voice meant to sound like a named actor, singer or public figure ('make my villain sound like a famous actor'), even when only a prompt or text is asked for: it handles consent and sound-alikes. Film shot workflow is cinewright-voice, which calls this; whole songs are musicwright. Also 'refresh voicewright'."
license: MIT
metadata:
  version: 0.9.4
---

# voicewright

Outcome: every voice exists as an entry in a `voices.json` bible with its sheet, reference clip and transcript, engine, model version, seed, pronunciation list and rights, and every delivered clip has a measured check line. Numbers catch faults; a person's ear decides. Mark anything unheard as unheard.

`VW` means `python scripts/vw.py` from this folder (run it, do not read it). Read one reference when its step needs it. Batch runners: `scripts/engines/voxcpm2.py` (default for cloning), `qwen3.py`, `chatterbox_run.py`, `indextts25.py`, `ming_run.py`, optional `voxmel_run.py` (personal projects only), `kitten_run.py` for CPU timing passes with preset voices (not for listening). Put the reference transcript in each clone job as `ref_text`.

## Step 0: freshness

Read `evergreen.json`. If `contradiction` is set or today is on or after `next_due`, say so in one line, do the task, then run `evergreen-refresh`. If `verify_at_use` is true, re-check engine and legal claims before relying on them: they age within weeks. The `ai-voice` everscout beat feeds refreshes when present.

## Step 1: rights first

- A real person's voice, including family or the user's own for others to use: written consent listing the uses, recorded in `rights.consent`, before any clip is touched. No consent, no clone. Ask for it; do not proceed on "they would not mind".
- "Sounds like <named actor, singer or public figure>": decline the imitation, in one sentence, and offer a designed voice from neutral traits. Do not write the name, or thinly veiled identifying details, into a prompt, and do not write a description of that person's manner instead, or offer the 'same effect'.
- Never promise a voice is exclusive or safe: [references/rights.md](references/rights.md).

## Step 2: pick the engine

By job, licence and hardware, one engine per project: [references/engines.md](references/engines.md). For a voice that speaks offline inside an app: [references/on-device.md](references/on-device.md). Say the pick and why in one line. Installing an engine, a node or a large model, and any paid API call, needs the user's yes first; use what is installed meanwhile. A non-commercial licence blocks shipping: check before the first render.

## Step 3: design a voice

1. A request like "a sassy maid" or "a gruff dwarf" is a character brief. Write trait prompts from it (pitch, resonance, texture, pace, behaviour), with no type word anywhere in the prompt, its avoid list included: [references/design.md](references/design.md). Traits widen the options; they have not beaten plain briefs by ear (2 to 2 in a blind listen). Never use an accent as a costume.
2. Make at least three truly different candidates on one fixed line: trait prompts that differ from each other, plus one plain-brief prompt unless the brief is a caricature (a type plus an attitude, like 'sassy maid', is one: leave the brief out of every prompt and file). Seeds alone do not count.
3. `VW cast --clips <candidates>`: replace any pair that fails, so the listener chooses between real alternatives.
4. `VW library <clip> --against <other bibles> <stock folder>`: a new voice must not be last month's narrator or an engine preset.
5. Level-match, then a blind listen on an askwright page when present (else a labelled list of files). The pick goes in the bible through `VW add`, with a sheet describing what was chosen.

## Stock presets

If the user chooses an engine preset, respect that: do not install anything or stall. Write the entry to the bible now with `rights.kind` `library`, the engine and preset name, and empty `refs`, and say two things: it is a stock voice other projects also use, and it is not locked until a reference clip is rendered.

## Step 4: lock it

`VW validate <bible>` must pass: [references/bible.md](references/bible.md). A voice with no engine, model version, seed or reference is not locked. A model update is a recast: re-test against the locked clips.

## Step 5: generate lines

Keep a line list with `text` for subtitles and `say` for the engine, and a pronunciation list per project: [references/generate.md](references/generate.md). Name clips per line. Generate through the locked reference and settings; change one thing per retry; budget several takes for acted lines. Direct by scene, the line before, and intent.

## Step 6: check every batch

```
VW measure <clips>               # level, noise, clipping, jumps, tail, sibilance, tones, flat reads
VW line <bible> <voice> <clips>  # nearest to its own voice in the bible, and close enough
VW cast <bible>                  # the cast stays apart
VW words <clips> --text lines.json --transcribe --lang en   # WER per clip: skipped, repeated, wrong words, wrong language, critical words
VW takes <bible> <voice> <takes> --text lines.json [--target-s 4.5] --json > t.json   # gate, rank, keep 2
VW review --takes t.json --out r.wav   # one clip to listen to
VW splice <take> <patch> --at 2.1-2.9 --out fixed.wav   # fix one phrase of a good take
```

`takes` drops takes with hard measure faults, over the error cap (or pace outliers without transcripts) or off the target length, then ranks the rest by speaker similarity. It ranks; a person picks, since searching on one score drags the others down. `words --transcribe` uses faster-whisper if installed (`pip install faster-whisper`, `VW setup --asr`); else pass `--asr transcripts.json` from any ASR. More accurate, with torch and transformers 5.27+: `--model cohere-nano` (450M, CPU, 14 languages) or `--model cohere` (2.1B, CUDA, about 4 GB VRAM). Both had WER 1.4% against 7.5% for faster-whisper small on 15 held-out clips of read speech. Neither reports the language or a confidence, so WRONGLANG and low-confidence UNSCORED need faster-whisper; a wrong `--lang` can pass unseen. CHECK and WRONGLANG exit 1; UNSCORED (under 1 s, low confidence) is no verdict. A wrong number, a lost or added negation, or a missing name listed under `critical` on the line is CHECK in `words` and a drop in `takes` even under the cap, since one such word changes what the line says ([thresholds](references/thresholds.md)). A clip with no speech (silence, a DC offset, low hiss) is a hard fault everywhere and never goes to ASR, which invents words for silence.

FAIL and DRIFT are not verdicts until heard, but do not deliver them unheard. Listen to `LISTEN:` lines too: they pass, and some are bad takes. What each number means and what it was calibrated on: [references/thresholds.md](references/thresholds.md). Speaker scores measure sameness, never quality; a score cannot prove a voice is good or not stereotyped.

## Step 7: finish

`VW finish <in> <out> --dest film|game|narration|audiobook|web|acx`. An unknown destination is an error: ask. Do not denoise unless `measure` finds noise; denoisers can add their own artifacts: [references/finish.md](references/finish.md). Use `mw.py master` for a final mix when musicwright is present. Audiobook and store rules, including disclosure: `references/rights.md`.

Demo clips on a GitHub README or wiki: MP4 over a waveform, uploaded as an attachment, per wikiwright's [audio-players.md](https://github.com/m4bwav/wikiwright/blob/master/skills/wikiwright/references/audio-players.md).

## Sfxwright, when installed

If the sfxwright plugin is present, hand it effects, foley and ambience, and read its `sounds.json` for the files. Room tone under a line stays here. The final mix belongs to neither: use `mw.py master` as above, or the film plugin. Without sfxwright, every step here still works.

## Output

The route, the bible path, per-clip check lines, what was heard and by whom, and disclosure duties for the destination.

## Rules

- Never state "no AI" or credit a human narrator for a generated voice.
- Prompts move delivery, not identity: fix identity with a reference, not longer direction.
- Samples published with the plugin must be voices with clear rights.

## While working: capture learnings

If the user corrects you, an error repeats, or a workaround turns up, add it to [LEARNINGS.md](LEARNINGS.md). If it proves a rule wrong, fix the rule, log it in [CHANGELOG.md](CHANGELOG.md) and set `contradiction` in `evergreen.json`.

## Maintenance

Evergreen unit, tier `fast`; state in `evergreen.json`. See [MAINTENANCE.md](MAINTENANCE.md), [RESEARCH.md](RESEARCH.md), [TESTS.md](TESTS.md), `evals/`.
