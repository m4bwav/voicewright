# Engines
<!-- harvestwright: al-kittentts https://github.com/KittenML/KittenTTS tier A 2026-12-03 (CPU draft row) -->

Checked 2026-12-22 from model cards, repositories, licence texts and votes. Only the order of the local cloning engines comes from listening, by one person on four invented voices: 2026-11-05 VoxCPM2 2, Qwen3-TTS 2, Chatterbox 0; 2026-11-06 VoxCPM2 2, Qwen3-TTS 1, Chatterbox 1, IndexTTS-2.5 0, Ming-3.0 tiny 0 (the agent's guess was shown first on three of the four, so not fully blind). VoxCPM2 goes first: it had no faults, where Qwen3 had a runaway clipped take. A default to try, not a ranking. VoxCPM2, Qwen3-TTS, Chatterbox and IndexTTS have had no new release since. Sources: repository `ai-docs/research/2026-11-04-engines.md` and [RESEARCH.md](../RESEARCH.md).

| job | hosted | local, in order to try |
|---|---|---|
| design from text | ElevenLabs Voice Design v4 | VoxCPM2, Qwen3-TTS, MOSS-VoiceGenerator (Apache-2.0) |
| clone a short clip | Eleven v4 Instant (refuses a sample that matches a protected library voice) | VoxCPM2, Qwen3-TTS, Chatterbox V3 (always watermarked; CPU only on an RTX 5060 Ti) |
| long narration | Eleven v4 | Qwen3-TTS 1.7B, MOSS-TTS v1.5, VoxCPM2; Kokoro for fast presets |
| acted emotion | Eleven v4 tags | IndexTTS-2.5 (`emo_ref` or `emo_vector` in its runner), Higgs TTS 3; budget many takes, systems under-act |
| dialogue | ElevenLabs Text to Dialogue | per line with frozen voices, then join |
| non-English | Eleven v4 | VoxCPM2, MOSS v1.5, Chatterbox V3 |
| CPU draft, no GPU | | KittenTTS 2 nano via `engines/kitten_run.py` (preset voices, no cloning; `--model pico` for the smallest). Measured 2026-12-03 on a 24-thread CPU, 3 lines, faster-whisper small.en: nano RTF 0.045, pico 0.028, Kokoro int8 ONNX 0.133; WER the same for all three (only number formatting, "42" for forty-two); download nano 29 MB, pico 13 MB, Kokoro 121 MB. Its pip package pulls torch, so give it its own venv. Apache-2.0 code and weights. Timing passes only: by ear (2026-12-05, 3 lines vs nano, pico, Kokoro) Kokoro won both lines that got a clear pick and KittenTTS is not pleasant to listen to, so never ship or review its audio; use Kokoro or a GPU engine for listenable drafts |
| real time | Cartesia Sonic, Eleven v4 Turbo | Kokoro, Pocket TTS; sanoTTS (0.3-9 MB, numpy-only, CPU RTF 0.04 for the 2.27M 'heart' voice, 0.006 for 294k 'heart-nano'; tiny/browser/ESP32 placeholder voices; quality unrated, no listening test; runtime MIT, rest GPL-3.0; harvest 2026-11-28 Ampixa sanoTTS, measured pip sanotts 0.5.8) |
| clone with transcript (optional) | | VoxMel-0.6B via `engines/voxmel_run.py`, 8 steps by default (guided Euler steps on the GRPO model, not a distilled student; 2026-11-20 test, 30 lines: WER 38.0% at 4 steps from a runaway stutter, 2.6% at 8, 1.0% at 32; RTF 1.09 / 1.22 / 2.05), using your own VoxMel install (`VOXMEL_HOME`). English and Chinese only. Code and weights Apache-2.0, but trained on Emilia (CC BY-NC): personal projects only, never anything that will be sold. Measured 2026-11-17 on one voice, three lines: similarity 0.894 vs VoxCPM2 0.822 with transcript, RTF about 1.0, 3.7 GB VRAM. Unheard; VoxCPM2 stays the default |
| conversion | ElevenLabs Voice Changer v2 | RVC (trained); Seed-VC is archived, GPL-3.0 |

An API call that names no ElevenLabs model still gets an old one. Name it: `eleven_v4` for speech, `eleven_ttv_v4` for design, `eleven_voice_changer_v2` for conversion. A hosted voice can end with its service: Hume's speech API answers since 2026-11-13 that it was retired. A voice ID does not move to another provider, so keep the source recordings and the rights note in the bible.

New since November, not heard here:

- ZONOS3-Mini (Apache-2.0, 100M parameters, 43 languages): clones, designs from age, accent and texture, runs on a CPU. Test it first, against the locked clips.
- Ming-3.0 (MIT) designs from a description too, and takes speed, pitch and emotion.
- LongCat-AudioDiT2 (MIT) clones with a transcript and has a two-step variant.
- Libra-TTS (Apache-2.0, 16 languages) has eight preset voices and no cloning.

Votes rank stock voices, not clones. Artificial Analysis, 2026-12-22: Qwen-Audio-3.1-TTS-Plus 1359, Eleven v4 Turbo 1346 and Voxtral 3.1 1344 lead. The best under a free licence are Ming-3.0 at 31st, Phonon 31M English 52nd, Kokoro 75th, Chatterbox 93rd and Qwen3-TTS 102nd. VoxCPM2 and IndexTTS are not listed.

VoxCPM2 clones closer when the job carries the reference transcript (`ref_text`): similarity 0.734 to 0.822 in the same 2026-11-17 test, RTF 1.03 to about 1.2. `voxcpm2.py` passes it whenever it is there.

Licence traps, read 2026-12-22. No commercial use: the weights of OmniVoice and F5-TTS (CC BY-NC), Voxtral, Breeze, Fish S2 Pro, VibeVoice (tagged MIT, but its card says research only), every Phonon model except 31M English. Fish Drama 3 allows it under USD 500,000 revenue, affiliates included; Tontaube V1.1 under EUR 200,000, with a credit; IndexTTS has revenue and user caps. Higgs TTS 3 is non-commercial except for a creator grant: podcasts, videos, audiobooks and posts on channels you own, with a credit. A game is not named there and a product or service is excluded, so ask Boson first. Read the licence on the day.

8 GB PC fits: VoxCPM2 on an RTX 3070, 63 cloned clips (14.3 minutes of audio) in about 25 minutes, 2026-12-23.

16 GB PC fits: Qwen3, VoxCPM2, Chatterbox, CosyVoice3, IndexTTS-2.5 and Ming-3.0 tiny (both rendered here 2026-11-06; Ming needs torch cu128 and `triton-windows` on Windows, not its cu118 pins). No: Drama 3. A Mac listing in mlx-audio is not a tested fit.

## Singing

Boundary, decided 2026-11-04: voicewright owns the voice's identity record, including a `singing` note in the bible; musicwright owns generating songs. No singing route here. The evidence for singing engines is the weakest in the survey and has no independent comparison.
