# Cohere Transcribe 2.0 vs faster-whisper small (2026-12-17)

Harvest of https://huggingface.co/CohereLabs/cohere-transcribe-2.0 (Apache-2.0, 2.1B, transformers 5.27 native).
Bench script and outputs: `voicewright-lab/asr_cohere/` (bench.py, dev.json, heldout.json, *_out.json). WER uses
`vw.norm_words` on both sides; faster-whisper small CPU int8 beam 5 (the `words` default) vs Cohere bf16 CUDA greedy,
English, RTX 5060 Ti.

| set | clips | faster-whisper small | cohere-transcribe-2.0 |
|---|---|---|---|
| dev: LibriSpeech dev-clean 0-14 | 15 | 18/335 = 5.37% | 8/335 = 2.39% |
| dev: Chatterbox takes | 16 | 2/212 = 0.94% | 0/212 = 0% |
| held-out: LibriSpeech dev-clean 15-29 | 15 | 16/214 = 7.48% | 3/214 = 1.40% |
| held-out: Qwen3 takes | 16 | 13/212 | 137/212 |
| RTF (dev / held-out) | | 0.275 / 0.523 | 0.067 / 0.137 |

All Qwen3 errors come from one broken take (dwarf_00, runaway "put put put..."): Cohere writes each repeat,
faster-whisper merged them into one garbage token. Both are far above the 0.15 cap; the other 15 Qwen3 takes are 0
errors for both. Peak VRAM 4.1 GB. No language id or confidence output. Verdict: adopt-partly, optional
`--model cohere`; default unchanged because it needs a GPU and a 3 GB torch install, and the language and
confidence gates need whisper.
