# A voice on the device

For an app that speaks offline with a voice of its own. Checked 2026-12-26. "Measured" was tried here, the rest is from the
linked page. **Not proven yet:** no voice made this way has been heard, so do not promise its quality.

## First choice: the phone's own voice

It costs nothing and often does the job. Android's Google engine takes exact sounds for a name, inside SSML:
`<phoneme alphabet="ipa" ph="...">`. Measured on an emulator; Android does not document it, so keep a test and send plain text
to other engines. Accents go by country. Asking for a voice that is not downloaded gave the default voice with no error, so
check its features for `notInstalled`. An app cannot add a voice to that engine.

## Train a small one

A large model invents the voice, and a small one learns it.

1. Design and pick the voice as usual (SKILL.md steps 1 to 4). The rights rules hold: nobody real is copied without consent.
2. Render 45 to 60 minutes with the locked reference, in passages of 4 to 12 seconds, from text like the app's own. Write
   numbers as words. Train on the text the engine was given, respellings included.
3. Drop clips that miss their words or run far off the pace: `VW words`, `VW measure`. Of 416 clips, 396 and 398 were kept
   for two voices.
4. Fine-tune [Piper](https://github.com/OHF-Voice/piper1-gpl/blob/main/docs/TRAINING.md) from a finished voice in the same
   language. Its guide uses 2,000 epochs for less than five hours of speech.
5. Export to ONNX. [sherpa-onnx](https://k2-fsa.github.io/sherpa/onnx/tts/piper.html) runs it on Android, iOS and desktops.
6. Compare it by ear with the phone's own voice, on the same lines.

## Training on an 8 GB card

Measured on an RTX 3070 with 396 clips (43 minutes), Docker on Windows:

- Batches of 16 fill the card. Batches of 8 with `--trainer.precision bf16-mixed` use about 5.5 GB.
- Keep the clips on a Docker volume. Read from a Windows folder, training ran at about half the speed.
- About 25 seconds an epoch, so 14 hours for 2,000.
- Piper writes its latest state every epoch, a sixth of the time. Every tenth is enough.
- Choose `--trainer.max_epochs` first: the learning rate is planned from it. `--model.warmstart_ckpt` starts from another
  voice; `--ckpt_path` goes on with your own run.

## Licences

- Piper and espeak-ng are GPL-3.0, and sherpa-onnx is Apache-2.0 but needs espeak-ng's data for Piper voices. Settle this
  before an app is given to anyone.
- A Piper voice's card names only its own recordings. Follow the chain back:
  [the list](https://github.com/OHF-Voice/piper1-gpl/blob/main/docs/COMMERCIAL_USE.md) of voices with nothing restrictive in
  it includes `en_US-kristin` and `en_US-john`, both from public domain readings.
- Check that the large model's licence lets its output train another model.
