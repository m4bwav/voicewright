# Research: voicewright

Current understanding lives in `references/`; sources in the repository's `ai-docs/research/2026-11-04-*.md`. The skill: [SKILL.md](SKILL.md). Changes: [CHANGELOG.md](CHANGELOG.md). Lessons: [LEARNINGS.md](LEARNINGS.md). Test runs: [TESTS.md](TESTS.md).

## Methods held for later (2026-11-28)

- Live voice (a real-time NPC or agent, not the offline line list): segment streaming text into stable clauses: hold final punctuation until whitespace follows, skip common abbreviations, cut at the next space past a cap (about 180 chars, 96 for the first clause to cut time to first audio), after a pause release only a complete comma or dash phrase; normalise numbers and symbols to words; synthesise clause N+1 while N plays in a bounded, strictly ordered queue. No latency numbers published. [blender-game-skills voice agent by Majid Manzarpour, MIT, read 2026-11-28]
- Lip sync from voicewright's clips: per-articulator visemes (jaw, lips, tongue, contacts each a critically damped spring, hard bilabial closure on p, b, m, a dominance-aware union so shapes stay in rig range) from phoneme timings, plus a check that the rig has the morph targets. Method lives with threewright; voicewright supplies clips and timings. [same author, MIT]

## Open questions

- 2026-12-03 harvest alla-podcast (awesome-llm-apps ai_news_and_podcast_agents / Beifong, Apache-2.0): news-to-podcast pipelines voice an LLM two-host script per line; Beifong's script prompt lets the model add facts beyond its sources, so its 'trusted sources' podcast is not grounded. If voicewright ever voices a news or report script, take the script from an everscout report and keep each line tied to a cited source; voicewright voices it, it does not write it.

- Does ZONOS3-Mini hold the locked voices as well as VoxCPM2, by `line` and by ear? Not run.
- Do trait prompts beat plain briefs by ear? One blind test tied 2 to 2; one take per condition is thin.
- Does a good line under 2 s need its own limit? On real speech 4% of them fall under 0.45.

## Search plan

Lists first, keywords second: new engines have names nobody searches for.

Subject (engines, licences, law):

- Hugging Face text-to-speech models by likes and by date, then each engine's repository and licence file
- ElevenLabs changelog and model pages
- congress.gov for S. 4591, the EU AI Act page, Steam's AI form

Tooling (runners, checkers):

- TTS Audio Suite and audio.cpp releases, the ComfyUI changelog, speaker models with an open licence

Practice (what people pick and report):

- Artificial Analysis speech and TTS Arena V2 (stock voices; keep the page's separate views apart)
- the `ai-voice` beat (`everscout.py leads --beat ai-voice --since <last_checked>`).

Testing (measuring sameness and quality):

- arXiv "speaker similarity", "speaker consistency", "voice clone evaluation"; Mini LibriSpeech for any new threshold

## Entries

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

### R-20261222-2 · 2026-12-22 · Engines since November: one small model to test, licences narrower than the page said
- Summary: No new release of VoxCPM2, Qwen3-TTS, Chatterbox, IndexTTS, MOSS-TTS, Kokoro or RVC. New and free to use: ZONOS3-Mini (Apache-2.0, 100M active parameters, 43 languages, cloning and design, CPU), LongCat-AudioDiT2 (MIT), Libra-TTS and Caramel-2 (Apache-2.0, preset voices). Higgs TTS 3 is a research and non-commercial licence with a grant for creators' own channels; Fish Drama 3 allows commercial use under USD 500,000 revenue; Tontaube V1.1 under EUR 200,000. `api.hume.ai/v0/tts` answers that it was retired on 2026-11-13. ElevenLabs: `eleven_ttv_v4` is the app's default for design, `eleven_voice_changer_v2` since 2026-12-14; calls that name no model get older ones.
- Track: subject, tooling
- Sources: https://huggingface.co/Zyphra/ZONOS3-Mini, https://huggingface.co/meituan-longcat/LongCat-AudioDiT2-NAR-3.5B, https://huggingface.co/fishaudio/drama-3, https://elevenlabs.io/docs/changelog, https://artificialanalysis.ai/text-to-speech/arena, model cards and licence files of the engines named
- Magnitude: 0.4
- Applied: references/engines.md

### R-20261222-3 · 2026-12-22 · A speaker model compares better than it judges
- Summary: SpeakerSleuth: ECAPA and WavLM pick the right one of three clips in 83 to 99% of cases, and reach 52 to 65% balanced accuracy when they must call a dialogue consistent at a limit. Measured here with CAM++ on Mini LibriSpeech, on 100 generated clips, and privately on 100 further speakers whose licence allows no thresholds from them: the same picture each time. Clip length is the other half: under 2 s the right speaker scores low by itself. cinewright-voice:R-20261222-4 has more on clones and acting styles.
- Track: testing, practice
- Sources: https://arxiv.org/abs/2601.04029 (table 2), https://www.openslr.org/31/
- Magnitude: 0.5
- Applied: `vw.py line`, references/thresholds.md, L-011, L-012

### R-20261222-4 · 2026-12-22 · Law: two US states on ads, an EU duty that has begun
- Summary: S. 4591 (NO FAKES) was reported on 2026-06-24 and has not passed. California SB 1050 (signed 2026-09-16, in force 2027-01-01) and New York's law (since 2026-06-09) make ads name synthetic performers; read in a law firm's summaries, not in the bill texts, which could not be loaded. EU AI Act: Article 50 applies since 2026-08-02, and Article 111 gave older systems until 2026-12-02 for machine-readable marks. Steam's form: no change in meaning. The ACX page loaded empty and was not re-read.
- Track: subject
- Sources: https://www.govinfo.gov/bulkdata/BILLSTATUS/119/s/BILLSTATUS-119s4591.xml, https://www.manatt.com/insights/newsletters/client-alert/california-joins-new-york-in-requiring-disclosure-of-synthetic-performers-in-advertising, https://www.manatt.com/insights/newsletters/client-alert/new-york-synthetic-performer-law-what-advertisers-need-to-know, https://artificialintelligenceact.eu/article/50/, https://artificialintelligenceact.eu/article/111/
- Magnitude: 0.2
- Applied: references/rights.md
