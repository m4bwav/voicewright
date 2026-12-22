# Handoff: voicewright

State on 2026-12-22, version 0.9.0. Start here.

## Where things are

- Public repository https://github.com/m4bwav/voicewright with a wiki (`ai-docs/notes/2026-11-06-github-wiki.md` says how to update it). everscout has the `ai-voice` beat.
- Versions and reasons: `skills/voicewright/CHANGELOG.md`; up to 0.5.3 in `ai-docs/notes/changelog-0.1-to-0.5.md`.
- Clone default: VoxCPM2 first (`research/2026-11-04-lab.md`). Worth verdict KEEP, 100% against 22%: `skills/voicewright/TESTS.md`.
- The social preview was uploaded on 2026-11-06 from `.github/images/social-preview.jpg`. To check it, ask GraphQL for `usesCustomOpenGraphImage`; the REST answer does not carry it.
- Lab audio is in a folder outside the repository. The VoxCPM2 pilot take was cleared for publishing on 2026-11-06 and is the README sample (PR #8).
- `vw.py line` compares voices first since 0.9.0. The measurement and its limits: `skills/voicewright/references/thresholds.md`.

## Engine installs that needed care

- IndexTTS-2.5: `uv sync` with no extras, because `flash-attn` in `accel` needs a CUDA toolkit. Licence terms: clips must not train or tune a commercial model; separate licence above 100 million monthly users or RMB 1 billion revenue.
- Ming-3.0 tiny: own venv, Python 3.10.15, torch 2.7.1+cu128 and `triton-windows`, because cu118 cannot drive an RTX 5060 Ti and `triton` has no Windows wheel. Text normalization off (no `pynini`). About 20 s per line.
- TTS Audio Suite in ComfyUI: from its requirements minus `pyworld`, which needs a C++ compiler and serves only RVC harvest/dio. Do not run its `install.py`, which can reinstall torch; add a named package only when a job needs that engine, dry run first. No suite engine has been rendered yet.

## Owed

1. Test ZONOS3-Mini (Apache-2.0, runs on a CPU) against the locked clips: `vw.py line` on the bake lines, then a blind listen against VoxCPM2.
2. Do good lines under 2 s need their own limit in `line`? On real speech 4% of them fall under 0.45. Measure on generated short lines first.
3. The eval case dwarf-same has not been run since `line` changed. Its planted line scores 0.259 and still fails by script.

## Rules that bind

Installs, paid APIs, real voices and outward posts need the owner. Do not publish lab audio until the owner clears it.
