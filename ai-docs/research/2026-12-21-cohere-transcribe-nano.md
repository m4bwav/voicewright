# Cohere Transcribe 2 Nano on CPU (2026-12-21)

Harvest of https://huggingface.co/CohereLabs/cohere-transcribe-2.0-nano (Apache-2.0, 450M, transformers 5.27 native).
Same clips, scorer and earlier columns as [the 2.1B test](2026-12-17-cohere-transcribe.md). Nano: CPU, float32, 6 threads,
greedy, English, other work running on the machine.

| set | clips | faster-whisper small, CPU | 2.1B, GPU | nano, CPU |
|---|---|---|---|---|
| dev: LibriSpeech and Chatterbox takes | 31 | 20/547 = 3.66% | 8/547 = 1.46% | 10/547 = 1.83% |
| held-out: LibriSpeech dev-clean 15-29 | 15 | 16/214 = 7.48% | 3/214 = 1.40% | 3/214 = 1.40% |
| held-out: Qwen3 takes | 16 | 13/212 | 137/212 | 255/212 |
| RTF (dev / held-out) | | 0.275 / 0.523 | 0.067 / 0.137 | 0.125 / 0.184 |

All Qwen3 errors come from the one broken take; the other 15 are clean for every model. RTF columns come from different
days and loads, so compare them loosely. `vw.py words` on three clips: 11 s nano, 10 s faster-whisper small.

No language label and no confidence in the output, so the default stays faster-whisper small. Not tested here: languages
other than English, clips under 4 s, word timestamps.
