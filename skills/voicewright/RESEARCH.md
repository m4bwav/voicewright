# Research: voicewright

Current understanding lives in `references/`; sources in the repository's `ai-docs/research/2026-11-04-*.md`.

## Methods held for later (2026-11-28)

- Live voice (a real-time NPC or agent, not the offline line list): segment streaming text into stable clauses: hold final punctuation until whitespace follows, skip common abbreviations, cut at the next space past a cap (about 180 chars, 96 for the first clause to cut time to first audio), after a pause release only a complete comma or dash phrase; normalise numbers and symbols to words; synthesise clause N+1 while N plays in a bounded, strictly ordered queue. No latency numbers published. [blender-game-skills voice agent by Majid Manzarpour, MIT, read 2026-11-28]
- Lip sync from voicewright's clips: per-articulator visemes (jaw, lips, tongue, contacts each a critically damped spring, hard bilabial closure on p, b, m, a dominance-aware union so shapes stay in rig range) from phoneme timings, plus a check that the rig has the morph targets. Method lives with threewright; voicewright supplies clips and timings. [same author, MIT]

## Open questions

- 2026-12-03 harvest alla-podcast (awesome-llm-apps ai_news_and_podcast_agents / Beifong, Apache-2.0): news-to-podcast pipelines voice an LLM two-host script per line; Beifong's script prompt lets the model add facts beyond its sources, so its 'trusted sources' podcast is not grounded. If voicewright ever voices a news or report script, take the script from an everscout report and keep each line tied to a cited source; voicewright voices it, it does not write it.

- Do denoisers hurt TTS output? No direct test found. Run one.
- Do trait prompts beat label prompts by ear? Blind test pending.
- Which local engine wins by ear? Bake-off limited to what is installed until more are approved.

## Search plan

Beat `ai-voice` leads (`everscout.py leads --beat ai-voice --since <last_checked>`); engine repos in its sources; TTS Arena; Artificial Analysis speech; ElevenLabs changelog; NO FAKES status; Steam AI disclosure; arXiv "speaker similarity" TTS.

### R-20261217-1 · 2026-12-17 · GRAFT: per-word pronunciation in zero-shot TTS
- Summary: Binds a short spoken sample of one word (any voice) to its position in the prompt so a codec-LM TTS says rare names right in the target voice. For voice bibles: keep a pronunciation-sample list for proper nouns; watch for an open implementation.
- Track: subject
- Sources: https://arxiv.org/abs/2607.02633
- Magnitude: minor
- Applied: none (note from the institutions backfill, technique-harvest candidates/inst-2026-backfill-keepers.json)

### R-20261219-1 · 2026-12-19 · The False Resonance: A Critical Examination of Emotion Embedding Similarity for Speech Generation Evaluation
- Summary: Cosine similarity of emotion2vec-style embeddings tracks speaker and wording, not emotion, under controlled tests. For voicewright: do not rank emotional takes by embedding similarity.
- Track: subject
- Sources: https://doi.org/10.21437/interspeech.2026-39
- Magnitude: minor
- Applied: none (note from the institutions backfill, technique-harvest candidates/inst-2026-backfill-b2-keepers.json)

### R-20261219-2 · 2026-12-19 · Toward Human-Aligned Judgement of Speech Emotion Similarity
- Summary: SES-Bench: human pairwise judgments of which candidate matches a reference's emotion, for testing automatic metrics. Watch item: a benchmark to validate any emotion-match scorer voicewright adopts.
- Track: subject
- Sources: https://arxiv.org/abs/2609.32504
- Magnitude: minor
- Applied: none (note from the institutions backfill, technique-harvest candidates/inst-2026-backfill-b2-keepers.json)

### R-20261220-1 · 2026-12-20 · Guidance at Pure Noise Erodes Speaker Similarity in Few-Step Token-Conditioned Flow-Matching TTS
- Summary: At 2-4 Euler steps, speaker similarity drops 1-6 points with WER unchanged; the loss comes from CFG on the first step. For voicewright: skip or reduce guidance on the first step when running few-step decoders.
- Track: subject
- Sources: https://arxiv.org/abs/2611.11179
- Magnitude: minor
- Applied: none (note from the institutions backfill, technique-harvest candidates/inst-2026-backfill-b3-keepers.json)

### R-20261220-2 · 2026-12-20 · Joint Residual Reweighting for Classifier Free Guidance in Flow-Matching Zero-Shot TTS
- Summary: Splits CFG into text, speaker and joint residuals to avoid the text-accuracy vs speaker-similarity trade-off. For voicewright: background on per-condition guidance weights in zero-shot clones.
- Track: subject
- Sources: https://arxiv.org/abs/2606.25672
- Magnitude: minor
- Applied: none (note from the institutions backfill, technique-harvest candidates/inst-2026-backfill-b3-keepers.json)

### R-20261221-1 · 2026-12-21 · Phonon 4.5M (9 voices) is non-commercial
- Summary: The small Phonon model is gated and CC BY-NC 4.0, like the 40M ones; only Phonon 31M English is Apache-2.0. Do not use the 4.5M voices in anything that may be sold.
- Track: subject
- Sources: https://huggingface.co/gradium/phonon-4.5m-en-9voices
- Magnitude: minor
- Applied: none (kept as a note)

### R-20261221-2 · 2026-12-21 · Trelis speaker-separation-1: split overlapping talkers
- Summary: Apache-2.0, 2.9 GB, and it takes speaker turns from a separate Nemotron diarization model. It would let a clone sample be cut from a recording where two people talk at once. Not run. Nothing here needs it yet: samples are recorded by one speaker, and generated scenes keep one file per line. Test it on a two-voice mix made from two known clips, scored against the originals, when such a recording turns up.
- Track: subject
- Sources: https://huggingface.co/Trelis/speaker-separation-1
- Magnitude: minor
- Applied: none (kept as a note)

### R-20261221-3 · 2026-12-21 · Directing a line: the feeling and where it turns
- Summary: PromptDub gets its gains by telling the speech model the scene, the vocal delivery and how the emotion moves inside the line, not one label for the whole line; listeners preferred it in 91% of blind comparisons. A `style` note for an instructable engine can carry the same three parts. Untested here.
- Track: subject
- Sources: https://arxiv.org/abs/2612.29967
- Magnitude: minor
- Applied: none (kept as a note)

### R-20261222-1 · 2026-12-22 · IndexTTS-2.5 stretches a line after its words are fixed
- Summary: Read in the source at commit d9e41aa. `duration_factor` multiplies the frame count once the speech tokens exist, so on one seed a single-segment line keeps its tokens and its length scales in a straight line; a second render at target / natural length lands on the target. Later segments are sampled again, since the noise drawn for the first one changes size, and the 0.2 s between segments does not scale. An emotion vector silently replaces an emotion clip. The web page scales the vector to a sum of 0.8 or less, a script calling `infer()` does not.
- Track: subject
- Sources: https://github.com/index-tts/index-tts (found through https://github.com/ishandutta2007/Awesome-Voice-Cloner)
- Magnitude: minor
- Applied: `scripts/engines/indextts25.py` job keys `target_s`, `duration_factor`, `emo_ref`, `emo_vector`, `emo_alpha`; references/generate.md
