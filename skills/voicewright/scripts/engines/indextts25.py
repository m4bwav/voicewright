# harvestwright: ishandutta2007-awesome-voice-cloner https://github.com/ishandutta2007/Awesome-Voice-Cloner tier - 2026-12-22
"""Run clone jobs on IndexTTS-2.5, from the clone's folder with its venv. Resumes: an existing output is skipped.

  cd <index-tts clone> && .venv/Scripts/python <this file> jobs.json

jobs.json is a list of {"out", "text", "ref", "seed"}; optional "lang" (default "EN") and:
  "target_s": 4.5         render to this length: one take at natural speed, then the same seed again at the factor that fits
  "duration_factor": 1.2  or set the factor yourself, 0.5 to 2.0; above 1 is slower
  "emo_ref": "sad.wav"    take the emotion from this clip and the voice from "ref"
  "emo_vector": {"sad": 0.7, "calm": 0.1}   or name the emotions, 0 to 1 (EMOTIONS below); not with emo_ref
  "emo_alpha": 0.6        strength of either, 0 to 1
The model hears only the first 15 s of ref and of emo_ref. Every job is checked before the model loads.
Licence: clips must not train or tune a commercial model; caps above 100M monthly users or RMB 1B revenue.
"""
import json
import os
import random
import sys
import time
from pathlib import Path

MODEL = "IndexTeam/IndexTTS-2.5"
EMOTIONS = ("happy", "angry", "sad", "afraid", "disgusted", "melancholic", "surprised", "calm")  # the model's order
LOW, HIGH = 0.5, 2.0  # duration_factor range
TOL = 0.02


def number(x, low, high):
    return isinstance(x, (int, float)) and not isinstance(x, bool) and low <= x <= high


def check(j):
    """What is wrong with one job, as a list."""
    bad = ["no %s" % k for k in ("out", "text", "ref") if not j.get(k)]
    if j.get("duration_factor") is not None and not number(j["duration_factor"], LOW, HIGH):
        bad.append("duration_factor must be %s to %s" % (LOW, HIGH))
    if j.get("target_s") is not None:
        if not number(j["target_s"], 0.1, 600):
            bad.append("target_s must be seconds, 0.1 to 600")
        if j.get("duration_factor") is not None:
            bad.append("target_s sets the factor itself: drop duration_factor")
    vec = j.get("emo_vector")
    if vec is not None:
        if not isinstance(vec, dict) or not vec:
            bad.append("emo_vector must name emotions, e.g. {\"sad\": 0.7}")
        else:
            bad += ["unknown emotion %s (known: %s)" % (k, ", ".join(EMOTIONS)) for k in vec if k not in EMOTIONS]
            bad += ["emotion %s must be 0 to 1" % k for k, x in vec.items() if not number(x, 0, 1)]
        if j.get("emo_ref"):
            bad.append("emo_ref and emo_vector together: the model would ignore emo_ref")
    if j.get("emo_alpha") is not None:
        if not number(j["emo_alpha"], 0, 1):
            bad.append("emo_alpha must be 0 to 1")
        if not j.get("emo_ref") and vec is None:
            bad.append("emo_alpha does nothing without emo_ref or emo_vector")
    return bad


def options(j, normalise):
    """infer() keywords for one job. normalise is the model's own normalize_emo_vec: its web page calls it, infer() does not."""
    kw = {"lang": j.get("lang", "EN")}
    if j.get("emo_ref"):
        kw["emo_audio_prompt"] = j["emo_ref"]
    if j.get("emo_vector"):
        kw["emo_vector"] = normalise([j["emo_vector"].get(k, 0.0) for k in EMOTIONS])
    if j.get("emo_alpha") is not None:
        kw["emo_alpha"] = j["emo_alpha"]
    if j.get("duration_factor") is not None:
        kw["duration_factor"] = j["duration_factor"]
    return kw


def to_length(shoot, target, tol=TOL):
    """shoot(factor) renders and returns seconds. Returns (factor, seconds, natural seconds) of the take left on disk.

    Speech scales with the factor and the silence between text segments does not, so a miss after the second take is
    fixed with a line through both. Out of range, the take at natural speed stays: rewrite the line instead.
    """
    natural = shoot(1.0)
    takes = [(abs(natural - target), 1.0, natural)]
    factor = target / natural if natural > 0 else 0
    while takes[-1][0] > tol * target and len(takes) < 3 and LOW <= factor <= HIGH:
        seconds = shoot(factor)
        takes.append((abs(seconds - target), factor, seconds))
        rise = (seconds - natural) / (factor - 1.0) if factor != 1.0 else 0
        factor = 1.0 + (target - natural) / rise if rise > 0 else 0
    best = min(takes)
    if best is not takes[-1] and best[1] != takes[-1][1]:
        shoot(best[1])
    return best[1], best[2], natural


def main():
    jobs = [j for j in json.loads(Path(sys.argv[1]).read_text(encoding="utf-8")) if not Path(j.get("out") or "").is_file()]
    bad = ["%s: %s" % (j.get("out") or "job without out", e) for j in jobs for e in check(j)]
    if bad:
        print("\n".join(bad), file=sys.stderr)
        return 2
    if jobs:
        import numpy as np
        import soundfile as sf
        import torch
        from indextts.infer_v2_5 import IndexTTS2
        tts = IndexTTS2(cfg_path="checkpoints/config.yaml", model_dir="checkpoints", use_bf16=True)
    for j in jobs:
        t = time.time()
        out = Path(j["out"])
        part = out.with_name(out.stem + ".part" + out.suffix)  # a stopped run must not leave a take that looks done
        out.parent.mkdir(parents=True, exist_ok=True)
        kw = options(j, tts.normalize_emo_vec)

        def shoot(factor=None):
            seed = j.get("seed", 0)
            random.seed(seed)
            np.random.seed(seed % 2**32)
            torch.manual_seed(seed)
            more = {} if factor is None else {"duration_factor": factor}
            tts.infer(spk_audio_prompt=j["ref"], text=j["text"], output_path=str(part), **kw, **more)
            return sf.info(str(part)).duration

        made = {}
        if j.get("target_s") is not None:
            factor, seconds, natural = to_length(shoot, j["target_s"])
            made = {"duration_factor": round(factor, 4), "natural_s": round(natural, 3)}
            if abs(seconds - j["target_s"]) > TOL * j["target_s"]:
                print("%s MISSED its length: %.2f s for %.2f s (%.2f s at natural speed); rewrite the line or change the target"
                      % (out.name, seconds, j["target_s"], natural), flush=True)
        else:
            seconds = shoot()
        os.replace(part, out)
        out.with_suffix(".json").write_text(json.dumps({**j, "model": MODEL, "infer": {**kw, **made}, "seconds": round(seconds, 3)}, indent=2) + "\n", encoding="utf-8")
        print("%s %.1fs audio in %.0fs" % (out.name, seconds, time.time() - t), flush=True)
    print("DONE", flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
