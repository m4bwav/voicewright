# voicewright

![voicewright banner](.github/images/banner.jpg)

Original, consistent voices for games, films, narration and stories, kept on disk so you can rebuild them a year later.

Generated voices tend to fail the same ways: ten characters collapse into a few voices, last month's narrator comes back, a line drifts into someone else, and the type you asked for arrives as a caricature. voicewright is an agent skill and a small script that turn each of those into a check, and leave the final call to your ear.

## What you get

- **Voice sheets and a blind listen.** A brief like "a sassy maid" becomes several candidates, some written as pitch, resonance, texture and pace, and you pick by ear. In our one blind test, trait prompts and plain briefs tied 2 to 2, so neither gets a free pass.
- **A voice bible.** One `voices.json` with the sheet, reference clip and transcript, hashes, engine, model version, seed, pronunciation list, and rights.
- **Measured checks.**

| command | question |
|---|---|
| `vw.py cast` | Are any two voices in this cast too close? |
| `vw.py library` | Is this new voice one we already used, or an engine preset? |
| `vw.py line` | Is this line still nearest to its own voice, or has it drifted? |
| `vw.py measure` | Clipping, noise floor, level jumps, long tails, sibilance, steady tones, flat reads, a take without speech |
| `vw.py say` | How should the engine read `O(n)`, `26x` or `5 kg`? |
| `vw.py words` | Did the take say what the script says, numbers and negations included? |
| `vw.py takes` | Which takes of a line are worth a listen? |
| `vw.py splice` | Can one phrase be replaced in a good take? |
| `vw.py validate` | Can every voice be rebuilt from these files? |
| `vw.py finish` | Trim and level for film, game, narration, audiobook or web |
| `vw.py review` | One clip of the whole batch to listen to |

- **Consent built in.** It will not clone a real person without written consent and declines imitations of named people, offering a designed voice instead.

## Hear it

Four short lines, all AI-generated with Qwen3-TTS (Apache-2.0 code and weights): three stock preset speakers and one voice designed from a text prompt. No real person's voice and no clones. Each take passed `vw.py measure` and `vw.py words --transcribe` (WER 0) and was the best of three seeds.

**Game NPC bark**: "Halt! Nobody passes the gate after dark."
Qwen3-TTS CustomVoice, preset `ryan`, instruct "a gruff town guard, firm and loud"

https://github.com/user-attachments/assets/c7b92dec-5e83-49e1-aee4-456b4d49fa64

**Narrator**: "Long before the city rose, the river carved this valley, one patient season at a time."
Qwen3-TTS CustomVoice, preset `aiden`, instruct "a calm documentary narrator, warm and measured"

https://github.com/user-attachments/assets/3828a944-7fe6-40f5-a482-75ba3601ff8a

**Designed character**: "Ah, a customer! Mind the jars. Some of them bite."
Qwen3-TTS VoiceDesign, prompt "an elderly shopkeeper with a thin, raspy, slightly high voice, playful and mischievous"

https://github.com/user-attachments/assets/8f8d55e2-e3c7-41e4-848a-1b3483e76d17

**Emotion control**: "We made it. We actually made it!"
Qwen3-TTS CustomVoice, preset `vivian`, instruct "overjoyed and breathless, close to tears, laughing with relief"

https://github.com/user-attachments/assets/0e4f3c6e-0ea7-4abe-8ab6-49a8b5b60d2a

Also: [a four-voice pilot scene](.github/samples/pilot-scene.mp3) (MP3, unmixed, no room tone). The scene and voices are invented, and all of it is AI-generated with VoxCPM2, the default clone engine.

## Install

New to this? Start with [Getting started](https://github.com/m4bwav/voicewright/wiki/Getting-Started).

```
claude plugin marketplace add m4bwav/voicewright
claude plugin install voicewright@voicewright
```

Google Antigravity: `agy plugin install https://github.com/m4bwav/voicewright`.

The bible and level checks need only Python 3.9+ ([how to install](https://github.com/m4bwav/voicewright/wiki/Install-Python)). Pitch and spectrum need numpy. Identity checks need numpy, onnxruntime and a 27 MB speaker model (`vw.py setup`; WeSpeaker CAM++, CC BY 4.0; [how to install](https://github.com/m4bwav/voicewright/wiki/Install-Python#add-numpy-onnxruntime-and-the-speaker-model)). `finish` and `review` need ffmpeg ([how to install](https://github.com/m4bwav/voicewright/wiki/Install-Ffmpeg)). Engines are separate: voicewright helps pick one and includes batch runners for VoxCPM2, Qwen3-TTS, Chatterbox, IndexTTS-2.5 (with a target length and an emotion per line), Ming-3.0, KittenTTS and VoxMel (personal projects only).

## How far to trust the numbers

The speaker thresholds come from 1,089 clips of 26 real speakers (Mini LibriSpeech): 2.7% of same-speaker pairs fall below 0.55 and 0.1% of different-speaker pairs reach it. A fixed limit is the weaker question, so `line` first asks which voice of the cast is nearest: it flags 0.5% of good lines and misses under 0.01% of swapped voices there. That is clean read speech, not generated or acted speech, and lines under 2 seconds score lower. Other clip thresholds are starter values, marked as such in [thresholds.md](skills/voicewright/references/thresholds.md). Nothing here detects metallic sound reliably, and a passing score does not mean a voice is good.

## Works with

Every partner is optional, and none imports another. `voices.json` is the file they share.

- [cinewright](https://github.com/m4bwav/cinewright): cinewright plans the shots, and voicewright gives each character one voice that stays the same across them. The bible extends cinewright's format, so an older film moves across with `VW migrate`.
- [musicwright](https://github.com/m4bwav/musicwright): voicewright keeps the voice's identity, including a singing note, and musicwright generates the songs. The singer and the speaker stay one person.
- [sfxwright](https://github.com/m4bwav/sfxwright): effects go there, and voicewright reads its `sounds.json`. Voices and effects end up in separate files a mix can balance.
- [askwright](https://github.com/m4bwav/askwright): candidates go on a blind, level-matched listening page. Identity scores don't predict which voice people pick.
- [grindwright](https://github.com/m4bwav/grindwright): the voice lane of a long game or film project, with each voice's provenance recorded.
- [everscout](https://github.com/m4bwav/everscout): the `ai-voice` beat feeds refreshes. Engine and legal claims go out of date within weeks.

Licensing and law notes are dated, not legal advice. More on the wiki's [Works with](https://github.com/m4bwav/voicewright/wiki/Works-With) page.

## Licence

MIT. See [SECURITY.md](SECURITY.md) to report a problem.
