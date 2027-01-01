# A voice on the device

For an app that speaks offline with a voice of its own. Checked 2027-01-01. "Measured" was tried here, the rest is from the
linked page. Five voices made this way read stories in an Android app. One listener preferred them to the phone's own voice,
mostly for the pacing, and rejected one as harsh. That is one pair of ears: compare on your own lines.

## First choice: the phone's own voice

It costs nothing and often does the job. Android's Google engine takes exact sounds for a name, inside SSML:
`<phoneme alphabet="ipa" ph="...">`. Measured on an emulator; Android does not document it, so keep a test and send plain text
to other engines. Accents go by country. Asking for a voice that is not downloaded gave the default voice with no error, so
check its features for `notInstalled`. An app cannot add a voice to that engine.

## Train a small one

A large model invents the voice, and a small one learns it.

1. Design and pick the voice as usual (SKILL.md steps 1 to 4). The rights rules hold: nobody real is copied without consent.
   Judge the sample hard, because its faults stay: a sample at 8 dB harmonics-to-noise and shimmer 15 gave a voice at 9 and 15
   that was called "way too harsh", and one at 17 and 6 gave 16 and 7 (L-019).
2. Render 45 to 60 minutes with the locked reference, in passages of 4 to 12 seconds, from text like the app's own. Write
   numbers as words. Train on the text the engine was given, respellings included.
3. Drop clips that miss their words or run far off the pace: `VW words`, `VW measure`. Of 416 clips, 396 and 398 were kept
   for two voices.
4. Fine-tune [Piper](https://github.com/OHF-Voice/piper1-gpl/blob/main/docs/TRAINING.md) from a finished voice in the same
   language. Its guide uses 2,000 epochs for less than five hours of speech.
5. Export to ONNX. [sherpa-onnx](https://k2-fsa.github.io/sherpa/onnx/tts/piper.html) runs it on Android, iOS and desktops.
6. Compare it by ear with the phone's own voice, on the same lines.

## When the app's text is fixed, practise that text

A small voice copies its teacher's melody on text it has practised and reads new text flatter. "Tune match" is the correlation
of its pitch with the teacher's on the same words, measured here on Piper voices taught by VoxCPM2:

| voice | practice | tune match |
|---|---|---|
| A, text it never practised | 859 epochs, then 2,000 | 0.36, then 0.37 |
| A, text it practised | 859 epochs, then 2,000 | 0.73, then 0.75 |
| B, its own stories before and after | 850 more epochs on 492 passages, 9 hours | 0.76, then 0.97 |
| C, its own stories, straight from Piper's `kristin` | 1,300 epochs on 588 passages, 14 hours | 0.97 |

- So more epochs do not help new text. Let the teacher read the app's own lines and train on those. With about 500 passages no
  general training is needed first.
- With few passages (117) the match reached only 0.65, and the voice swallowed the first sound of a passage ("Here's" heard as
  "if"). A comma and a word gap before the first sound mostly cured it. So did averaging its weights with the voice from before
  practice, 70 to 30.
- Send the app's text in the passages that were practised, two or three sentences at a time. Sentences sent one by one scored
  0.65 where whole passages scored 0.75, and left longer gaps between sentences (0.66 s against 0.50 in the teacher's clips).
- Once a voice has practised a line, leave that line with that voice.

## In the app

- Fixed text needs no text rules on the phone. Turn it into Piper's sound numbers on the PC and give those to ONNX Runtime:
  no espeak-ng in the app, and exact sounds for every name.
- espeak-ng gets ordinary words wrong too ("husband" with an S, "World War roman two"), and speech-to-text writes the right word
  anyway. Compare every word with the [CMU dictionary](https://github.com/cmusphinx/cmudict) and read the differences. Read
  words that change with the sentence (lead, live, wound) in place.
- Weights stored as 16-bit numbers and widened on loading halve the file, 64 MB to 32, with a difference 34 to 47 dB down.
- Voices differ in loudness. Level every passage by its average, and round off the peaks.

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
  before an app is given to anyone. Sound numbers made beforehand leave both out of the app.
- A Piper voice's card names only its own recordings. Follow the chain back:
  [the list](https://github.com/OHF-Voice/piper1-gpl/blob/main/docs/COMMERCIAL_USE.md) of voices with nothing restrictive in
  it includes `en_US-kristin` and `en_US-john`, both from public domain readings.
- Check that the large model's licence lets its output train another model.
