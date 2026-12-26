"""Timing passes (not for listening: judged unpleasant by ear 2026-12-05) on a CPU with KittenTTS 2 nano or pico (preset voices, no cloning, no GPU). Resumes: an existing output is skipped.

  python kitten_run.py jobs.json [--model nano|pico]

harvestwright: al-kittentts https://github.com/KittenML/KittenTTS tier A 2026-12-03
Needs `pip install kittenml` (Apache-2.0, KittenML) in its own venv: it pulls torch, transformers and spaCy,
and spaCy wants `en_core_web_sm` installed as a wheel in the same venv. Weights are Apache-2.0 and download
from the Hub on first use: nano int8 about 29 MB with its English text front end, pico int4 about 13 MB.
jobs.json is a list of {"out", "text", "voice"?, "language"?, "speed"?}. Voice is a preset name (English:
Eleanor, Martha, Serena, Iris, Grace, Edith, Otis, Vincent, Max, Danny); none means the language's first voice.
Use it for drafts and timing passes, not finals: the voice is a preset and cannot match a cast voice.
"""
import argparse
import json
import sys
import time
from pathlib import Path

MODELS = {"nano": ("KittenML/kitten-tts-2-nano", None), "pico": ("KittenML/kitten-tts-2-pico", "int4")}


def check(j):
    """What is missing in one job, as a list. The engine writes a wav even for an empty text."""
    return ["no %s" % k for k in ("out", "text") if not str(j.get(k) or "").strip()]


def pending(jobs):
    return [j for j in jobs if not Path(j["out"]).exists()]


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("jobs")
    ap.add_argument("--model", choices=sorted(MODELS), default="nano")
    a = ap.parse_args(argv)
    jobs = json.loads(Path(a.jobs).read_text(encoding="utf-8"))
    bad = ["job %d (%s): %s" % (i, j.get("out") or "?", ", ".join(check(j))) for i, j in enumerate(jobs, 1) if check(j)]
    if bad:
        raise SystemExit("bad jobs, nothing was made: " + "; ".join(bad))
    jobs = pending(jobs)
    if not jobs:
        print("DONE", flush=True)
        return 0
    import soundfile as sf
    from kittenml import KittenTTS

    repo, weights = MODELS[a.model]
    tts = KittenTTS(repo, weights=weights) if weights else KittenTTS(repo)
    for j in jobs:
        t = time.time()
        out = Path(j["out"])
        out.parent.mkdir(parents=True, exist_ok=True)
        kw = {k: j[k] for k in ("voice", "language", "speed") if k in j}
        audio = tts.generate(j["text"], **kw)
        sf.write(str(out), audio, tts.sample_rate)
        secs = len(audio) / tts.sample_rate
        rtf = (time.time() - t) / secs if secs else 0.0
        out.with_suffix(".json").write_text(json.dumps({**j, "model": repo, "weights": weights or "int8", "device": "cpu"}, indent=2) + "\n", encoding="utf-8")
        print("%s %.1fs audio rtf=%.3f" % (out.name, secs, rtf), flush=True)
    print("DONE", flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
