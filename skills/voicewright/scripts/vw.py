#!/usr/bin/env python3
"""voicewright: voice bible, measurements and checks. Standard library for the bible and level checks; numpy adds
pitch and spectrum; numpy + onnxruntime + a 27 MB speaker model add identity checks. Every number is a heuristic
calibrated as stated in references/thresholds.md; a person's ear is the final test."""
# Harvest provenance (2026-11-28): ampixa-open-tts-lb https://github.com/Ampixa/open-tts-leaderboard (Apache-2.0, ideas and settings);
# ampixa-hindi-leak https://github.com/Ampixa/hindi-leak-detector (no licence, ideas only, nothing copied). Used by `words`.
# harvestwright: crunchymurmur-transcription https://github.com/a-streetcoder/crunchymurmur-transcription tier - 2026-12-14
# (MIT, idea only: decide no-speech before ASR, so silence and DC offsets never reach a transcriber). Used by the no-speech gate.
# harvestwright: coherelabs-cohere-transcribe-2.0 https://huggingface.co/CohereLabs/cohere-transcribe-2.0 model - 2026-12-17
# (Apache-2.0 weights, written from the card's documented calls). Used by `words --model cohere` (cohere_transcriber).
# harvestwright: coherelabs-cohere-transcribe-2.0-nano https://huggingface.co/CohereLabs/cohere-transcribe-2.0-nano model - 2026-12-21
# (Apache-2.0 weights, the same calls). Used by `words --model cohere-nano`.
# harvestwright: ishandutta2007-awesome-ai-meeting-notes https://github.com/ishandutta2007/Awesome-AI-Meeting-Notes tier - 2026-12-16
# (its entry https://github.com/silverstein/minutes, MIT, idea only: count the words that carry the meaning apart from WER).
# Used by the critical-word check in `words` and `takes`.
import argparse
import csv
import array
import hashlib
import io
import itertools
import json
import math
import os
import re
import shutil
import subprocess
import sys
import tempfile
import urllib.request
import wave
from pathlib import Path

VERSION = "0.9.4"
SCHEMA = 1
MODEL_URL = "https://github.com/k2-fsa/sherpa-onnx/releases/download/speaker-recongition-models/wespeaker_en_voxceleb_CAM++.onnx"
MODEL_NAME = "wespeaker_en_voxceleb_CAM++.onnx"

# Provisional thresholds on CAM++ cosine. references/thresholds.md says what each was calibrated on.
T = {
    "cast_fail": 0.55,      # two voices in a cast this close read as one speaker
    "cast_warn": 0.45,
    "library_fail": 0.55,   # same scale, across projects and stock voices
    "pitch_warn_st": 4.0,   # line pitch away from the reference; starter value, means listen
    "wps_low": 1.5,         # words per second, slower is a likely runaway; starter value
    "wps_high": 4.5,        # faster is a likely rush; starter value
    "line_floor": 0.55,     # floor for a line against its own reference, in a bible with no other voice to compare
    "line_low": 0.45,       # the same floor once other voices are compared too: the nearest one decides first
    "clip_peak": -0.1,      # dBFS
    "noise_floor": -60.0,
    "jump_db": 6.0,         # median speech level step between neighbouring phrases
    "tail_s": 0.5,
    "sibilance_db": 0.0,    # 5-9 kHz against 1-4 kHz in the loudest frames
    "tone_db": 8.0,
    "wer_warn": 0.15,       # words: WER or CER over this is CHECK; starter value, uncalibrated
    "wrong_lang_prob": 0.5,  # words: another detected language at this probability is WRONGLANG
    "asr_min_s": 1.0,       # words: shorter clips are UNSCORED
    "asr_min_logprob": -1.0,  # words: whisper mean log-prob under this is UNSCORED (its own default cut)
    "speech_floor_db": -50.0,  # no-speech gate: 50 ms frame RMS after DC removal; 10 dB over the ACX noise limit
    "min_speech_s": 0.2,    # no-speech gate: less than this above the floor is no speech
}

# Loudness per destination. Whole-mix targets are marked: they do not apply to a line on its own.
DEST = {
    "acx": {"rms": (-23, -18), "peak": -3, "noise": -60, "rate": 44100, "note": "ACX; human narration unless authorized"},
    "audiobook": {"rms": (-23, -18), "peak": -3, "noise": -60, "rate": 44100, "note": "ACX numbers as the yardstick"},
    "narration": {"lufs": -16, "peak": -1, "rate": 48000, "note": "Apple podcast spec, -16 LKFS +/-1"},
    "film": {"lufs": -27, "peak": -2, "rate": 48000, "note": "dialogue-gated streaming delivery, secondary sources"},
    "game": {"lufs": -24, "peak": -1, "rate": 48000, "whole_mix": True, "note": "-24 console, -18 mobile apply to the mix; lines stay consistent with each other"},
    "web": {"lufs": -16, "peak": -1, "rate": 48000, "note": "web video"},
}


def die(msg, code=2):
    print("ERROR " + msg)
    sys.exit(code)


# ---- audio reading

def to_wav(path, rate=None):
    """Return (path, is_temp). Converts through ffmpeg when the file is not plain PCM16 mono at the wanted rate."""
    try:
        with wave.open(str(path), "rb") as w:
            if w.getsampwidth() == 2 and w.getnchannels() == 1 and (rate is None or w.getframerate() == rate):
                return str(path), False
    except (wave.Error, EOFError):
        pass
    if not shutil.which("ffmpeg"):
        die("%s is not 16-bit mono WAV and ffmpeg is missing" % path)
    fd, tmp = tempfile.mkstemp(suffix=".wav")
    os.close(fd)
    cmd = ["ffmpeg", "-y", "-v", "error", "-i", str(path), "-ac", "1", "-c:a", "pcm_s16le"]
    if rate:
        cmd += ["-ar", str(rate)]
    subprocess.run(cmd + [tmp], check=True, stdin=subprocess.DEVNULL)
    return tmp, True


def read_pcm(path, rate=None):
    p, temp = to_wav(path, rate)
    with wave.open(p, "rb") as w:
        sr = w.getframerate()
        a = array.array("h")
        a.frombytes(w.readframes(w.getnframes()))
    if temp:
        os.unlink(p)
    if sys.byteorder == "big":
        a.byteswap()
    return a, sr


def db(x):
    return 20 * math.log10(x) if x > 1e-9 else -180.0


def frame_rms(a, sr, ms=50):
    n = max(1, int(sr * ms / 1000))
    out = []
    for i in range(0, max(1, len(a) - n + 1), n):
        chunk = a[i:i + n]
        out.append(math.sqrt(sum(s * s for s in chunk) / max(1, len(chunk))) / 32768.0)
    return out


def speech_seconds(a, sr, ms=50):
    """Seconds of frames above the absolute speech floor once the DC offset is removed. The other level checks
    compare frames with the loudest one, so digital silence, a constant offset or dither all read as voiced;
    this one decides no-speech before any ASR, which would otherwise invent words for it."""
    if not a:
        return 0.0
    mean = sum(a) / len(a)
    n = max(1, int(sr * ms / 1000))
    floor = 32768.0 * 10 ** (T["speech_floor_db"] / 20)
    hits = 0
    for i in range(0, max(1, len(a) - n + 1), n):
        chunk = a[i:i + n]
        if math.sqrt(sum((s - mean) ** 2 for s in chunk) / max(1, len(chunk))) > floor:
            hits += 1
    return round(hits * ms / 1000, 2)


def no_speech(seconds):
    return seconds < T["min_speech_s"]


def measure_clip(a, sr):
    """Level, then spectrum and pitch only when there is speech to measure (pitch on a DC offset is noise)."""
    m = measure_level(a, sr)
    if no_speech(m.get("speech_s", 0.0)):
        m["spectrum"] = "skipped: no speech"
    else:
        m.update(measure_spectrum(a, sr))
    return m


def measure_level(a, sr):
    """Standard library only."""
    if not a:
        return {"error": "empty"}
    peak = max(abs(min(a)), abs(max(a))) / 32768.0
    clipped = sum(1 for s in a if abs(s) >= 32700)
    frames = frame_rms(a, sr)
    dbs = [db(f) for f in frames]
    top = max(dbs)
    speech = [i for i, d in enumerate(dbs) if d > top - 30]
    quiet = sorted(dbs)[:max(1, len(dbs) // 10)]
    r = {
        "duration_s": round(len(a) / sr, 2), "rate": sr, "peak_db": round(db(peak), 1), "clipped_samples": clipped,
        "rms_db": round(db(math.sqrt(sum(s * s for s in a) / len(a)) / 32768.0), 1),
        "noise_floor_db": round(sum(quiet) / len(quiet), 1),
        "speech_s": speech_seconds(a, sr),
    }
    if speech:
        r["speech_rms_db"] = round(db(math.sqrt(sum(frames[i] ** 2 for i in speech) / len(speech))), 1)
        r["tail_s"] = round((len(dbs) - 1 - speech[-1]) * 0.05, 2)
        r["head_s"] = round(speech[0] * 0.05, 2)
        # phrases: runs of speech split by 200 ms or more of silence; compare neighbouring medians
        phrases, cur, gap = [], [], 0
        for i in range(speech[0], speech[-1] + 1):
            if dbs[i] > top - 30:
                cur.append(dbs[i])
                gap = 0
            else:
                gap += 1
                if gap >= 4 and cur:
                    phrases.append(cur)
                    cur = []
        if cur:
            phrases.append(cur)
        meds = [sorted(p)[len(p) // 2] for p in phrases if len(p) >= 4]
        r["max_phrase_jump_db"] = round(max([abs(x - y) for x, y in zip(meds, meds[1:])] or [0.0]), 1)
    return r


def need_numpy():
    try:
        import numpy
        return numpy
    except ImportError:
        return None


def measure_spectrum(a, sr):
    """Needs numpy. Sibilance, high-frequency cutoff, spectral flatness, steady tones, pitch."""
    np = need_numpy()
    if np is None:
        return {"spectrum": "skipped: numpy missing"}
    x = np.asarray(a, dtype=np.float64) / 32768.0
    n = 2048
    if len(x) < n * 2:
        return {"spectrum": "skipped: clip too short"}
    win = np.hanning(n)
    fr = np.lib.stride_tricks.sliding_window_view(x, n)[::n // 2] * win
    p = np.abs(np.fft.rfft(fr, axis=1)) ** 2
    f = np.fft.rfftfreq(n, 1 / sr)
    e = p.sum(axis=1)
    loud = p[e > np.percentile(e, 60)]
    avg = loud.mean(axis=0) + 1e-14

    def band(lo, hi):
        return float(avg[(f >= lo) & (f < hi)].mean()) if hi <= sr / 2 + 1 and ((f >= lo) & (f < hi)).any() else None
    r = {}
    mid, sib = band(1000, 4000), band(5000, min(9000, sr / 2))
    if mid and sib:
        r["sibilance_db"] = round(10 * math.log10(sib / mid), 1)
    ldb = 10 * np.log10(avg)
    above = f[ldb > ldb.max() - 70]
    r["hf_cutoff_hz"] = int(above.max()) if len(above) else 0
    hi = (f >= 4000) & (f < min(8000, sr / 2))
    if hi.any():
        r["flatness_4_8k"] = round(float(np.exp(np.log(avg[hi]).mean()) / avg[hi].mean()), 3)
    if len(x) > sr * 30:  # held vowels read as tones on short clips, so joined tracks only: 1 Hz bins, against a median baseline (L-001)
        nl = min(sr, len(x) // 2)
        lf = np.lib.stride_tricks.sliding_window_view(x, nl)[::nl // 2] * np.hanning(nl)
        lp = 10 * np.log10((np.abs(np.fft.rfft(lf, axis=1)) ** 2).mean(axis=0) + 1e-14)
        ff = np.fft.rfftfreq(nl, 1 / sr)
        k = 61
        step = lp[::4]
        base = np.interp(np.arange(len(lp)), np.arange(len(step)) * 4,
                         np.median(np.lib.stride_tricks.sliding_window_view(np.pad(step, k // 2, mode="edge"), k), axis=1))
        d = (lp - base)[(ff > 500) & (ff < min(8000, sr / 2))]
        fb = ff[(ff > 500) & (ff < min(8000, sr / 2))]
        if len(d):
            i = int(d.argmax())
            r["tone_peak_db"], r["tone_peak_hz"] = round(float(d[i]), 1), int(fb[i])
    r.update(pitch(x, sr, np))
    r.update(formants(x, sr, np))
    return r


def formants(x, sr, np):
    """Median F1-F3 by LPC on the loudest 30 ms frames, at 10 kHz with order 12 (kHz + 2). For comparing takes of one voice; no pass mark."""
    n = int(sr * 0.03)
    if sr < 10000 or len(x) < n * 5:
        return {}
    fr = np.lib.stride_tricks.sliding_window_view(x, n)[::n // 2]
    e = (fr ** 2).sum(axis=1)
    fs, order, tracks = 10000.0, 12, []
    m = int(n * fs / sr)
    for f in fr[np.argsort(e)[::-1][:max(5, len(fr) // 3)]]:
        y = np.fft.irfft(np.fft.rfft(f)[:m // 2 + 1], m)   # band-limit and resample, so every rate is measured alike
        y = np.append(y[0], y[1:] - 0.97 * y[:-1]) * np.hamming(m)
        c = np.correlate(y, y, "full")[m - 1:m + order]
        if c[0] <= 0:
            continue
        toeplitz = np.array([[c[abs(i - j)] for j in range(order)] for i in range(order)]) + np.eye(order) * c[0] * 1e-6
        roots = np.roots(np.r_[1.0, -np.linalg.solve(toeplitz, c[1:])])
        roots = roots[roots.imag > 0]
        hz, bw = np.angle(roots) * fs / (2 * np.pi), -np.log(np.abs(roots) + 1e-12) * fs / np.pi
        peaks = np.sort(hz[(hz > 150) & (hz < 4500) & (bw < 500)])
        if len(peaks) >= 3:
            tracks.append(peaks[:3])
    if len(tracks) < 5:
        return {}
    return {"formants_hz": [int(v) for v in np.median(np.array(tracks), axis=0)]}


def pitch(x, sr, np):
    """Median F0 by a normalized autocorrelation over voiced frames, 60-500 Hz. Measure a dry line, never a mix."""
    step = max(1, sr // 8000)
    y = x[::step]
    fs = sr / step
    n = int(fs * 0.04)
    lo, hi = int(fs / 500), int(fs / 60)
    vals = []
    if len(y) <= n + hi:
        return {}
    gate = np.sqrt((y ** 2).mean()) * 0.5
    for i in range(0, len(y) - n - hi, int(fs * 0.01)):
        a = y[i:i + n]
        if np.sqrt((a ** 2).mean()) < gate:
            continue
        best, lag = 0.0, 0
        c = np.correlate(y[i:i + n + hi], a, "valid")
        e = np.sqrt(np.convolve(y[i:i + n + hi] ** 2, np.ones(n), "valid")) * np.sqrt((a ** 2).sum()) + 1e-12
        nc = c / e
        seg = nc[lo:hi]
        if len(seg):
            lag = int(seg.argmax()) + lo
            best = float(nc[lag])
            # prefer the shortest lag near the best, which avoids octave-low errors
            peaks = [k for k in range(1, len(seg) - 1) if seg[k] > best * 0.93 and seg[k] >= seg[k - 1] and seg[k] >= seg[k + 1]]
            if peaks:
                lag = peaks[0] + lo
        if best > 0.6 and lag:
            y0, y1, y2 = nc[lag - 1], nc[lag], nc[lag + 1] if lag + 1 < len(nc) else nc[lag]
            den = y0 - 2 * y1 + y2
            vals.append(fs / (lag + (0.5 * (y0 - y2) / den if abs(den) > 1e-9 else 0.0)))
    if len(vals) < 5:
        return {"f0_note": "too few voiced frames"}
    v = np.array(vals)
    st = 12 * np.log2(v / np.median(v))
    return {"f0_median_hz": round(float(np.median(v)), 1), "f0_range_st": round(float(np.percentile(st, 95) - np.percentile(st, 5)), 1),
            "voiced_share": round(len(vals) / max(1, int((len(y) - n - hi) / (fs * 0.01))), 2)}


def judge(m):
    """Return (errors, warnings) for one measured clip. Heuristics, not verdicts."""
    e, w = [], []
    if "speech_s" in m and no_speech(m["speech_s"]):
        e.append("no speech: %s s above %s dBFS after DC removal (silence, offset or hiss: re-render)"
                 % (m["speech_s"], T["speech_floor_db"]))
    if m.get("clipped_samples", 0) > 2 or m.get("peak_db", -99) >= T["clip_peak"]:
        e.append("clipping: peak %s dB, %s samples" % (m.get("peak_db"), m.get("clipped_samples")))
    if m.get("noise_floor_db", -99) > T["noise_floor"]:
        (e if m["noise_floor_db"] > -40 else w).append("noise floor %s dB (want %s or lower)" % (m["noise_floor_db"], T["noise_floor"]))
    if m.get("max_phrase_jump_db", 0) > T["jump_db"]:
        w.append("level jump %s dB between phrases" % m["max_phrase_jump_db"])
    if m.get("tail_s", 0) > T["tail_s"]:
        w.append("tail %s s: trim and listen for junk" % m["tail_s"])
    if m.get("sibilance_db", -99) > T["sibilance_db"]:
        w.append("sibilance %s dB: 5-9 kHz is above 1-4 kHz" % m["sibilance_db"])
    if m.get("tone_peak_db", 0) > T["tone_db"]:
        w.append("steady tone %s dB at %s Hz: check the joined track, notch if real" % (m["tone_peak_db"], m.get("tone_peak_hz")))
    if m.get("f0_range_st") is not None and m["f0_range_st"] < 2.5:
        w.append("flat read: pitch range %s semitones" % m["f0_range_st"])
    return e, w


# ---- speaker embedding (optional extras)

def cache_dir():
    return Path(os.environ.get("VOICEWRIGHT_CACHE") or Path.home() / ".cache" / "voicewright")


def model_path():
    return cache_dir() / MODEL_NAME


def embedder():
    np = need_numpy()
    try:
        import onnxruntime as ort
    except ImportError:
        ort = None
    if np is None or ort is None:
        die("identity checks need numpy and onnxruntime: pip install numpy onnxruntime", 3)
    if not model_path().is_file():
        die("speaker model missing: run `vw.py setup` (downloads 27 MB, WeSpeaker CAM++, CC BY 4.0)", 3)
    s = ort.InferenceSession(str(model_path()), providers=["CPUExecutionProvider"])
    return np, s


def fbank(a, np):
    """80-dim log mel with per-utterance mean removal, Kaldi-like, at 16 kHz."""
    x = np.asarray(a, dtype=np.float64)
    fl, sh, nfft = 400, 160, 512
    if len(x) < fl:
        x = np.pad(x, (0, fl - len(x)))
    fr = np.lib.stride_tricks.sliding_window_view(x, fl)[::sh].copy()
    fr -= fr.mean(axis=1, keepdims=True)
    fr[:, 1:] -= 0.97 * fr[:, :-1]
    fr[:, 0] *= 0.03
    fr *= np.hanning(fl + 1)[:-1] ** 0.85
    sp = np.abs(np.fft.rfft(fr, nfft)) ** 2
    mel = lambda h: 1127 * np.log(1 + h / 700.0)
    pts = np.linspace(mel(20.0), mel(8000.0), 82)
    bins = mel(np.fft.rfftfreq(nfft, 1 / 16000.0))
    fb = np.zeros((80, nfft // 2 + 1))
    for i in range(80):
        l, c, r = pts[i], pts[i + 1], pts[i + 2]
        fb[i] = np.maximum(0, np.minimum((bins - l) / (c - l), (r - bins) / (r - c)))
    feat = np.log(np.maximum(sp @ fb.T, 1e-10))
    return (feat - feat.mean(axis=0)).astype(np.float32)


def embed(paths, ctx=None):
    np, s = ctx or embedder()
    out = []
    for p in paths:
        a, _ = read_pcm(p, 16000)
        f = fbank(a, np)
        names = [i.name for i in s.get_inputs()]
        v = s.run(None, {names[0]: f[None]})[0][0]
        out.append(v / (np.linalg.norm(v) + 1e-9))
    return out


def centroid(paths, ctx):
    np = ctx[0]
    v = np.mean(embed(paths, ctx), axis=0)
    return v / (np.linalg.norm(v) + 1e-9)


# ---- the bible

def sha(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def bible_file(p):
    p = Path(p)
    if p.is_dir():
        for c in (p / "voices.json", p / "bibles" / "voices.json"):
            if c.is_file():
                return c
        return p / "voices.json"
    return p


def load(p):
    f = bible_file(p)
    if not f.is_file():
        die("no bible at %s" % f)
    return f, json.loads(f.read_text(encoding="utf-8"))


def write_lf(f, text):
    """Path.write_text has no newline argument before Python 3.10."""
    with open(f, "w", encoding="utf-8", newline="\n") as h:
        h.write(text)


def save(f, d):
    f.parent.mkdir(parents=True, exist_ok=True)
    write_lf(f, json.dumps(d, indent=2, ensure_ascii=False) + "\n")


def voice_id(v):
    return v.get("id") or v.get("character")


def root_of(f):
    return f.parent.parent if f.parent.name == "bibles" else f.parent


def bible_errors(f, d):
    """Rebuild contract: a new session on any product must be able to remake each voice from this file."""
    errs, warns = [], []
    if d.get("schema") != SCHEMA:
        warns.append("schema is %s, expected %s: run `vw.py migrate`" % (d.get("schema"), SCHEMA))
    root = root_of(f)
    seen = set()
    for v in d.get("voices", []):
        i = voice_id(v) or "?"
        if i in seen:
            errs.append("%s: duplicate id" % i)
        seen.add(i)
        for k in ("sheet", "refs", "engine", "rights"):
            if not v.get(k):
                errs.append("%s: missing %s" % (i, k))
        eng = v.get("engine") or {}
        for k in ("name", "model"):
            if not eng.get(k):
                errs.append("%s: engine.%s missing, cannot rebuild" % (i, k))
        if eng and not (eng.get("seed") is not None or eng.get("voice_id") or (v.get("refs"))):
            errs.append("%s: no seed, voice id or reference to rebuild from" % i)
        if not (eng.get("model_version") or eng.get("version")):
            warns.append("%s: engine.model_version not pinned" % i)
        for r in v.get("refs") or []:
            fp = root / r.get("file", "")
            if not fp.is_file():
                errs.append("%s: reference %s missing" % (i, r.get("file")))
            elif r.get("sha256") and sha(fp) != r["sha256"]:
                errs.append("%s: reference %s changed (sha256 differs)" % (i, r.get("file")))
            elif not r.get("sha256"):
                warns.append("%s: reference %s has no hash" % (i, r.get("file")))
            if not r.get("text"):
                errs.append("%s: reference %s has no transcript" % (i, r.get("file")))
        rt = v.get("rights") or {}
        kind = rt.get("kind") if isinstance(rt, dict) else None
        if isinstance(rt, dict):
            if kind == "real-person" and not rt.get("consent"):
                errs.append("%s: a real person's voice with no consent record" % i)
            if kind not in ("designed", "real-person", "library", "self", None):
                warns.append("%s: unknown rights.kind %s" % (i, kind))
            if not rt.get("licence"):
                warns.append("%s: rights.licence missing (the engine's output terms)" % i)
    return errs, warns


def cmd_init(a):
    f = bible_file(a.path)
    if f.exists():
        die("%s exists" % f)
    save(f, {"schema": SCHEMA, "voices": []})
    print("wrote %s" % f)


def cmd_add(a):
    f, d = load(a.bible)
    v = json.loads(Path(a.voice_json).read_text(encoding="utf-8"))
    if voice_id(v) in [voice_id(x) for x in d["voices"]]:
        die("%s already in the bible; edit it and raise its version" % voice_id(v))
    root = root_of(f)
    for r in v.get("refs", []):
        fp = root / r["file"]
        if fp.is_file():
            r["sha256"] = sha(fp)
    v.setdefault("version", 1)
    d["voices"].append(v)
    save(f, d)
    errs, warns = bible_errors(f, d)
    print("added %s; %d errors, %d warnings" % (voice_id(v), len(errs), len(warns)))
    for x in errs:
        print("ERROR " + x)
    return 1 if errs else 0


def cmd_validate(a):
    f, d = load(a.bible)
    errs, warns = bible_errors(f, d)
    for x in errs:
        print("ERROR " + x)
    for x in warns:
        print("warn  " + x)
    print("%d voices, %d errors, %d warnings" % (len(d.get("voices", [])), len(errs), len(warns)))
    return 1 if errs else 0


def cmd_migrate(a):
    """cinewright's voices.json to this schema. Keeps `character`, so cinewright keeps reading the file."""
    f, d = load(a.bible)
    root = root_of(f)
    n = 0
    for v in d.get("voices", []):
        v.setdefault("id", v.get("character"))
        v.setdefault("version", 1)
        rt = v.get("rights")
        if isinstance(rt, str):
            v["rights"] = {"kind": "designed", "note": rt}
        for r in v.get("refs") or []:
            fp = root / r.get("file", "")
            if fp.is_file() and not r.get("sha256"):
                r["sha256"] = sha(fp)
        n += 1
    d["schema"] = SCHEMA
    if a.dry_run:
        print(json.dumps(d, indent=2, ensure_ascii=False))
    else:
        save(f, d)
    print("migrated %d voices" % n)


def cmd_card(a):
    """Print everything needed to rebuild one voice."""
    f, d = load(a.bible)
    for v in d["voices"]:
        if voice_id(v) == a.voice:
            print(json.dumps(v, indent=2, ensure_ascii=False))
            return 0
    die("no voice %s" % a.voice)


# ---- checks

def cmd_measure(a):
    bad = 0
    for p in a.files:
        pcm, sr = read_pcm(p)
        m = measure_clip(pcm, sr)
        e, w = judge(m)
        if a.json:
            print(json.dumps({"file": str(p), **m, "errors": e, "warnings": w}))
        else:
            print("%s  %s" % (p, " ".join("%s=%s" % kv for kv in m.items())))
            for x in e:
                print("  FAIL " + x)
            for x in w:
                print("  warn " + x)
        bad += bool(e)
    return 1 if bad else 0


def voice_clips(f, v):
    root = root_of(f)
    return [str(root / r["file"]) for r in v.get("refs", []) if (root / r["file"]).is_file()]


def pairs_report(names, vecs, fail, warn):
    np = need_numpy()
    rows = []
    for i in range(len(names)):
        for j in range(i + 1, len(names)):
            rows.append((float(np.dot(vecs[i], vecs[j])), names[i], names[j]))
    rows.sort(reverse=True)
    bad = 0
    for s, x, y in rows:
        tag = "FAIL" if s >= fail else "warn" if s >= warn else "ok"
        bad += tag == "FAIL"
        if tag != "ok":
            print("%s %.3f %s / %s" % (tag, s, x, y))
    if rows:
        print("closest %.3f (%s / %s), mean %.3f, %d pairs, %d too close" % (rows[0][0], rows[0][1], rows[0][2], sum(r[0] for r in rows) / len(rows), len(rows), bad))
    return bad


def cmd_cast(a):
    """Variety: every pair in a bible, or in a folder of one clip per voice."""
    ctx = embedder()
    if a.clips:
        names = [Path(p).stem for p in a.clips]
        vecs = embed(a.clips, ctx)
    else:
        f, d = load(a.bible)
        names, vecs = [], []
        for v in d["voices"]:
            c = voice_clips(f, v)
            if not c:
                print("warn %s has no reference to compare" % voice_id(v))
                continue
            names.append(voice_id(v))
            vecs.append(centroid(c, ctx))
    return 1 if pairs_report(names, vecs, T["cast_fail"], T["cast_warn"]) else 0


def cmd_library(a):
    """Originality: one new clip against every voice in the libraries and stock folders."""
    ctx = embedder()
    np = ctx[0]
    new = centroid(a.clip, ctx)
    rows = []
    for lib in a.against:
        lp = Path(lib)
        if lp.is_dir() and not (lp / "voices.json").is_file() and not (lp / "bibles" / "voices.json").is_file():
            for w in sorted(lp.rglob("*.wav")):
                rows.append((float(np.dot(new, embed([w], ctx)[0])), str(w)))
        else:
            f, d = load(lib)
            for v in d["voices"]:
                c = voice_clips(f, v)
                if c:
                    rows.append((float(np.dot(new, centroid(c, ctx))), "%s:%s" % (f, voice_id(v))))
    rows.sort(reverse=True)
    for s, n in rows[:a.top]:
        print("%s %.3f %s" % ("FAIL" if s >= T["library_fail"] else "ok  ", s, n))
    bad = [r for r in rows if r[0] >= T["library_fail"]]
    print("%d compared, %d too close (fail at %.2f)" % (len(rows), len(bad), T["library_fail"]))
    return 1 if bad else 0


def line_warnings(st, seconds, words):
    """Faults that identity misses. They ask for a listen and do not change the exit code."""
    out = []
    if st is not None and abs(st) > T["pitch_warn_st"]:
        out.append("PITCH")
    if words and seconds > 0:
        wps = words / seconds
        if wps < T["wps_low"]:
            out.append("SLOW %.1f w/s" % wps)
        elif wps > T["wps_high"]:
            out.append("FAST %.1f w/s" % wps)
    return out


def sidecar_words(path):
    """Word count from the .json the engine runners write beside a clip, if any."""
    f = Path(path).with_suffix(".json")
    try:
        return len(json.loads(f.read_text(encoding="utf-8")).get("text", "").split())
    except (OSError, ValueError, AttributeError):
        return 0


def listen_bar(sims):
    """Under this a line is worth a listen: line_floor, or the batch's mean minus 2 SD when that is higher.

    Never DRIFT: every batch has a lowest line. With 5 lines or fewer none can sit 2 SD below the mean."""
    if len(sims) < 6:
        return T["line_floor"]
    mean = sum(sims) / len(sims)
    return max(T["line_floor"], mean - 2 * math.sqrt(sum((s - mean) ** 2 for s in sims) / len(sims)))


def line_verdict(own, others, bar, listen):
    """(tag, note) of one line. own: similarity to its own reference; others: {voice id: similarity}.

    A speaker model names the nearest of a few voices far better than it says yes or no at a limit (references/thresholds.md)."""
    who = max(others, key=others.get) if others else None
    if who is not None and others[who] > own:
        return "DRIFT", " nearer to %s (%.3f)" % (who, others[who])
    if own < bar:
        return "DRIFT", ""
    return "ok", " LISTEN:LOW" if own < listen else ""


def other_voices(f, d, vid, ref, ctx):
    """References of the bible's other voices, and why some are left out. Nearest means nothing against a twin (`cast` reports it)."""
    near, left_out = {}, []
    for v in d["voices"]:
        o = voice_id(v)
        if o == vid:
            continue
        c = voice_clips(f, v)
        r = centroid(c, ctx) if c else None
        if r is None:
            left_out.append("%s (no reference clip)" % o)
        elif float(ctx[0].dot(ref, r)) >= T["cast_fail"]:
            left_out.append("%s (too close to %s, run `vw.py cast`)" % (o, vid))
        else:
            near[o] = r
    return near, left_out


def cmd_line(a):
    """Consistency: is each line nearest to its own voice in the bible, and close enough to that voice's reference."""
    ctx = embedder()
    np = ctx[0]
    f, d = load(a.bible)
    v = next((x for x in d["voices"] if voice_id(x) == a.voice), None)
    if not v:
        die("no voice %s" % a.voice)
    c = voice_clips(f, v)
    if not c:
        die("%s has no reference" % a.voice)
    ref = centroid(c, ctx)
    near, left_out = other_voices(f, d, a.voice, ref, ctx)
    vecs = embed(a.lines, ctx)
    sims = [float(np.dot(ref, e)) for e in vecs]
    bar, listen = T["line_low"] if near else T["line_floor"], listen_bar(sims)
    bad = 0
    refpcm, sr = read_pcm(c[0])
    rs = measure_spectrum(refpcm, sr)
    for p, e, s in zip(a.lines, vecs, sims):
        pcm, sr2 = read_pcm(p)
        m = measure_spectrum(pcm, sr2)
        note = ""
        st = None
        if rs.get("f0_median_hz") and m.get("f0_median_hz"):
            st = 12 * math.log2(m["f0_median_hz"] / rs["f0_median_hz"])
            note = " f0 %+.1f st" % st
        for w in line_warnings(st, len(pcm) / sr2, sidecar_words(p)):
            note += " LISTEN:" + w
        tag, why = line_verdict(s, {k: float(np.dot(r, e)) for k, r in near.items()}, bar, listen)
        bad += tag == "DRIFT"
        print("%s %.3f%s%s %s" % (tag, s, why, note, p))
    print("%d lines, mean %.3f, bar %.3f, %d drift, compared with %d other voice(s)" % (len(sims), sum(sims) / len(sims), bar, bad, len(near)))
    if left_out:
        print("not compared: " + ", ".join(left_out))
    return 1 if bad else 0


def cmd_setup(a):
    if getattr(a, "asr", None):
        make_transcriber(a.asr)
        print("faster-whisper model %s ready" % a.asr)
    p = model_path()
    if p.is_file():
        print("speaker model present: %s" % p)
        return 0
    p.parent.mkdir(parents=True, exist_ok=True)
    print("downloading 27 MB to %s" % p)
    urllib.request.urlretrieve(MODEL_URL, str(p) + ".part")
    os.replace(str(p) + ".part", p)
    print("sha256 %s" % sha(p))
    return 0


# ---- finish and review

def cmd_finish(a):
    """Trim and level for a destination. No denoiser: a check must find noise first (references/finish.md)."""
    if a.dest not in DEST:
        die("unknown destination %s; one of %s" % (a.dest, ", ".join(DEST)))
    if not shutil.which("ffmpeg"):
        die("finish needs ffmpeg")
    t = DEST[a.dest]
    Path(a.out).parent.mkdir(parents=True, exist_ok=True)
    trim = "silenceremove=start_periods=1:start_threshold=-50dB:start_silence=0.05,areverse,silenceremove=start_periods=1:start_threshold=-50dB:start_silence=0.15,areverse"
    if "lufs" in t:
        level = "loudnorm=I=%d:TP=%d:LRA=11" % (t["lufs"], t["peak"])
        if a.short:  # loudness normalization misjudges very short clips: use a plain gain instead
            pcm, sr = read_pcm(a.input)
            gain = t["lufs"] + 3 - measure_level(pcm, sr).get("speech_rms_db", -20)
            level = "volume=%.1fdB,alimiter=limit=%.3f" % (gain, 10 ** (t["peak"] / 20))
    else:
        pcm, sr = read_pcm(a.input)
        gain = sum(t["rms"]) / 2 - measure_level(pcm, sr)["rms_db"]
        level = "volume=%.1fdB,alimiter=limit=%.3f" % (gain, 10 ** (t["peak"] / 20))
    cmd = ["ffmpeg", "-y", "-v", "error", "-i", a.input, "-af", trim + "," + level, "-ac", "1", "-ar", str(t["rate"]), "-c:a", "pcm_s16le", a.out]
    subprocess.run(cmd, check=True, stdin=subprocess.DEVNULL)
    print("%s: %s (%s)" % (a.out, a.dest, t["note"]))
    return 0


def review_files(a):
    """Clips named on the command line, then the kept takes from a `vw.py takes --json` file."""
    files = list(a.files or [])
    if getattr(a, "takes", None):
        files += json.loads(Path(a.takes).read_text(encoding="utf-8")).get("keep", [])
    return files


def cmd_review(a):
    """Join a batch into one review clip with gaps, and write the list of what plays when."""
    files = review_files(a)
    if not files:
        die("nothing to review")
    if not shutil.which("ffmpeg"):
        die("review needs ffmpeg")
    t, rows, inputs = 0.0, [], []
    tmp = tempfile.mkdtemp()
    try:
        lst = Path(tmp) / "l.txt"
        gap = Path(tmp) / "gap.wav"
        subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "lavfi", "-i", "anullsrc=r=48000:cl=mono", "-t", "0.7", "-c:a", "pcm_s16le", str(gap)], check=True, stdin=subprocess.DEVNULL)
        for i, p in enumerate(files):
            c = Path(tmp) / ("c%d.wav" % i)
            subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", p, "-ac", "1", "-ar", "48000", "-c:a", "pcm_s16le", str(c)], check=True, stdin=subprocess.DEVNULL)
            pcm, sr = read_pcm(c)
            rows.append("%7.2f  %s" % (t, p))
            t += len(pcm) / sr + 0.7
            inputs += ["file '%s'" % c.as_posix(), "file '%s'" % gap.as_posix()]
        lst.write_text("\n".join(inputs), encoding="utf-8")
        Path(a.out).parent.mkdir(parents=True, exist_ok=True)
        subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "concat", "-safe", "0", "-i", str(lst), "-c:a", "pcm_s16le", a.out], check=True, stdin=subprocess.DEVNULL)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    write_lf(Path(a.out + ".txt"), "\n".join(rows) + "\n")
    print("%s: %d clips, %.1f s; timing in %s.txt" % (a.out, len(files), t, a.out))
    return 0


# ---- words, takes, splice
# Harvest 2026-11-28: built-in ASR, normalising, CJK CER, word lists, WRONGLANG and UNSCORED in `words` follow
# Ampixa open-tts-leaderboard (Apache-2.0; ideas and settings) and Ampixa hindi-leak-detector (no licence; ideas only).

ONES = "zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen eighteen nineteen".split()
TENS = "_ _ twenty thirty forty fifty sixty seventy eighty ninety".split()
ABBR = {"mr": "mister", "mrs": "missus", "ms": "miz", "dr": "doctor", "st": "saint", "vs": "versus", "etc": "etcetera"}


# Numbers as a transcriber writes them against numbers as a voice says them: readings, spoken_items, pair_words.
# harvestwright: minimax-audio-tools https://github.com/MiniMax-AI/audio-tools tier - 2026-12-22
# (its num2words folder is LGPL: only the list of forms, cardinal, ordinal, year and money, was used, no code.)
SCALES = [(1000, "thousand"), (10 ** 6, "million"), (10 ** 9, "billion"), (10 ** 12, "trillion")]
ORDINAL = {"one": "first", "two": "second", "three": "third", "five": "fifth", "eight": "eighth", "nine": "ninth",
           "twelve": "twelfth"}
ORDINAL.update({t: t[:-1] + "ieth" for t in TENS[2:]})
BIG = ["hundred"] + [n for _, n in SCALES]
CURRENCY = {"$": ("dollar", "dollars", "cent", "cents"), "£": ("pound", "pounds", "penny", "pence"),
            "€": ("euro", "euros", "cent", "cents")}
# $20, $5.50, $2 million; 2.5, 5.30; 1.2.3; 105, 3rd
NUMERAL = re.compile(r"([$£€])\s?([0-9]+)(?:\.([0-9]+))?(\s(?:thousand|million|billion|trillion)\b)?(?!\w|\.[0-9])"
                     r"|(?<![\w.])([0-9]+)\.([0-9]+)(?!\w|\.[0-9])"
                     r"|(?<![\w.])([0-9]{1,15}(?:\.[0-9]{1,15}){2,})(?!\w|\.[0-9])"
                     r"|(?<!\w)([0-9]{1,15})(st|nd|rd|th)?(?!\w)")
AMOUNT = re.compile(r"\s*(?:percent|thousand|million|billion|trillion)\b")


def say_number(n, link=()):
    """0 to 999 trillion as words; larger numbers stay digits. link=("and",) gives one hundred and five."""
    if n < 20:
        return [ONES[n]]
    if n < 100:
        return [TENS[n // 10]] + ([ONES[n % 10]] if n % 10 else [])
    for size, name in [(100, "hundred")] + SCALES:
        if n < 1000 or size <= n < size * 1000 and size > 100:
            low = n % size
            return say_number(n // size, link) + [name] + (list(link if low < 100 else ()) + say_number(low, link) if low else [])
    return [str(n)]


def cardinals(n):
    """The ways to say a whole number: plain first, then with "and" (everywhere, or only the last), with "a" for one, as a
    year in pairs."""
    plain, linked = say_number(n), say_number(n, ("and",))
    last = len(linked) - 1 - linked[::-1].index("and") if "and" in linked else 0
    out = [plain, linked, [w for i, w in enumerate(linked) if w != "and" or i == last]]
    out += [["a"] + w[1:] for w in out if w[0] == "one" and w[1:2] and w[1] in BIG]
    if 1100 < n < 2100 and n % 100:
        low = n % 100
        out.append(say_number(n // 100) + (["oh"] if low < 10 else []) + say_number(low))
    return out


def readings(m, dots=False):
    """Every way to say one written number, a list of words each; the first is the default. Only a number that can be a
    time or a price (5.30, 9.99, $5.50: two places, no percent or million after it) may leave its point out (five
    thirty, five fifty); dots=True puts that reading first."""
    sign, whole, part, scale, left, right, chain, n, suffix = m.groups()

    def pair(a, b):
        return say_number(int(a)) + (["oh"] if b[0] == "0" else []) + say_number(int(b))

    if chain:  # 1.2.3
        nums = [say_number(int(c)) for c in chain.split(".")]
        return [sum(nums, []), nums[0] + [w for c in nums[1:] for w in ["point"] + c]]
    if n:
        if suffix:
            return [w[:-1] + [ORDINAL.get(w[-1], w[-1] + "th")] for w in cardinals(int(n))]
        out = cardinals(int(n))
        if n[0] == "0" and len(n) > 1:  # 05, 007: digit by digit
            out += [[z if c == "0" else ONES[int(c)] for c in n] for z in ("zero", "oh")]
            if dots and len(n) == 2:  # the minutes of 5:05
                return out[-1:] + out[:-1]
        return out
    if left:
        out = [w + ["point"] + [ONES[int(c)] for c in right] for w in cardinals(int(left))]
        if len(right) != 2 or AMOUNT.match(m.string, m.end()):
            return out
        return [pair(left, right)] + out if dots else out + [pair(left, right)]
    one, many, cent, cents = CURRENCY[sign]
    if scale or len(part or "") != 2:
        frac = ["point"] + [ONES[int(c)] for c in part] if part else []
        unit = [scale.strip()] if scale else []
        return [w + frac + unit + [one if whole == "1" and not part and not scale else many] for w in cardinals(int(whole))]
    units = [w + [one if int(whole) == 1 else many] for w in cardinals(int(whole))]
    if part == "00":
        return units
    low = say_number(int(part)) + [cent if part == "01" else cents]
    out = [w + low for w in units] + [w + ["and"] + low for w in units] if int(whole) else [low, ["zero", many] + low]
    return [pair(whole, part)] + out if dots else out + [pair(whole, part)]


def is_cjk(text):
    return any("぀" <= c <= "ヿ" or "㐀" <= c <= "鿿" or "가" <= c <= "힯" for c in text or "")


def spoken_items(s, dots=False):
    """The line as normalised words, each written number as the list of its readings."""
    s = s.lower()
    # "1,500" is one number: drop a comma that sits between a digit and a group of three digits
    s = "".join("" if c == "," and 0 < i < len(s) - 3 and s[i - 1].isdigit() and s[i + 1:i + 4].isdigit()
                and not s[i + 4:i + 5].isdigit() else c for i, c in enumerate(s))

    def words(t):
        t = "".join(c if c.isalnum() or c.isspace() else ("" if c in "'’" else " ") for c in t)
        return [x for w in t.split() for x in (say_number(int(w)) if w.isdigit() and w.isascii() else [ABBR.get(w, w)])]

    if is_cjk(s):
        return words(s)
    s = re.sub(r"\bper cent\b", "percent", re.sub(r"(?<=\d)\s?%", " percent ", s))
    out, at = [], 0
    for m in NUMERAL.finditer(s):
        out += words(s[at:m.start()]) + [readings(m, dots)]
        at = m.end()
    return out + words(s[at:])


def norm_words(s, dots=False):
    """Lower case, no punctuation, apostrophes dropped, numbers and a few abbreviations spelled out.
    Seed-TTS (arXiv 2406.02430) scores WER on normalised text; both sides go through this."""
    return [w for x in spoken_items(s, dots) for w in (x[0] if isinstance(x, list) else [x])]


def pair_words(ref_text, hyp_text):
    """The script's and the transcript's normalised words. A number written in digits takes the reading that the
    other side has in words ("one hundred and five", "nineteen eighty seven"), else its default; words stay as they
    are, so a lost "and" is still a lost word."""
    def pair(sides):
        said = [[None if isinstance(x, list) else x for x in items] for items in sides]
        out = []
        for items in sides:
            line = []
            for x in items:
                if isinstance(x, list):
                    fits = [w for w in x if any(phrase_count(t, w) for t in said)]
                    x = max(fits, key=len) if fits else x[0]
                    line += x
                else:
                    line.append(x)
            out.append(line)
        return out

    pairs = [pair([spoken_items(ref_text), spoken_items(hyp_text)])]
    if len(re.findall(r"\d\.\d", ref_text)) != len(re.findall(r"\d\.\d", hyp_text)):  # 5.30 here, 5:30 there
        pairs.append(pair([spoken_items(ref_text, True), spoken_items(hyp_text, True)]))
    return min(pairs, key=lambda p: sum(edit_counts(*p)))


def edit_counts(ref, hyp):
    """Substitutions, deletions, insertions of hyp against ref (Levenshtein with backtrace).
    The WER and CER of Seed-TTS (arXiv 2406.02430) and VALL-E (arXiv 2301.02111) count exactly these."""
    n, m = len(ref), len(hyp)
    d = [[0] * (m + 1) for _ in range(n + 1)]
    for i in range(n + 1):
        d[i][0] = i
    for j in range(m + 1):
        d[0][j] = j
    for i in range(1, n + 1):
        for j in range(1, m + 1):
            d[i][j] = min(d[i - 1][j] + 1, d[i][j - 1] + 1, d[i - 1][j - 1] + (ref[i - 1] != hyp[j - 1]))
    i, j, sub, dele, ins = n, m, 0, 0, 0
    while i or j:
        if i and j and d[i][j] == d[i - 1][j - 1] + (ref[i - 1] != hyp[j - 1]):
            sub += ref[i - 1] != hyp[j - 1]
            i, j = i - 1, j - 1
        elif i and d[i][j] == d[i - 1][j] + 1:
            dele += 1
            i -= 1
        else:
            ins += 1
            j -= 1
    return sub, dele, ins


def error_rate(ref_text, hyp_text, chars=False):
    """WER, or CER with chars=True, plus the counts. From Seed-TTS (arXiv 2406.02430)."""
    r, h = pair_words(ref_text, hyp_text)
    if chars:
        r, h = list("".join(r)), list("".join(h))
    s, dl, i = edit_counts(r, h)
    return (s + dl + i) / max(1, len(r)), s, dl, i


def clip_key(path):
    """(voice, line id, take) from `<voice>_<id>_t<take>`, else (None, stem, None)."""
    stem = Path(path).stem
    head, sep, take = stem.rpartition("_t")
    if sep and take.isdigit() and "_" in head:
        voice, _, lid = head.partition("_")
        return voice, lid, int(take)
    return None, stem, None


def line_id(path, ids):
    """Which of the script's ids a clip belongs to, or None: `<voice>_<id>_t<take>`, `<id>_t<take>` or `<id>`.
    Voice and id may hold underscores themselves; 1 in the script fits 01 in the file name."""
    stem = Path(path).stem
    head, sep, take = stem.rpartition("_t")
    names = ([head] if sep and take.isdigit() else []) + [stem]
    for n in names:
        fits = [k for k in ids if n == k or n.endswith("_" + k)]
        if fits:
            return max(fits, key=len)
    for n in names:
        last = n.rpartition("_")[2]
        fits = [k for k in ids if k.isdigit() and last.isdigit() and int(k) == int(last)]
        if len(fits) == 1:
            return fits[0]
    return None


def csv_rows(p, raw):
    rows = list(csv.DictReader(io.StringIO(raw, newline=""), delimiter="\t" if p.suffix.lower() == ".tsv" else ","))
    if rows and "text" not in rows[0] and "target_s" not in rows[0]:
        die("%s: the first row must name the columns, `text` among them" % p)
    out = []
    for r in rows:
        r = {k: v for k, v in r.items() if k and v}
        if "target_s" in r:
            r["target_s"] = float(r["target_s"])
        if "critical" in r:
            r["critical"] = [x.strip() for x in r["critical"].split(";") if x.strip()]
        out.append(r)
    return out


def load_lines(texts):
    """--text: literal lines, a text file (one line per clip), or a line list (.csv, .tsv or .json with id, text and
    target_s, or a dict id -> text). Returns (by_id, in_order)."""
    if texts and len(texts) == 1 and Path(texts[0]).is_file():
        p = Path(texts[0])
        raw = p.read_text(encoding="utf-8-sig")
        if p.suffix.lower() in (".csv", ".tsv"):
            d = csv_rows(p, raw)
            return {x["id"]: x for x in d if "id" in x}, d
        if p.suffix.lower() == ".json":
            d = json.loads(raw)
            if isinstance(d, dict):
                d = [{"id": k, "text": v} if isinstance(v, str) else dict(v, id=k) for k, v in d.items()]
            return {str(x["id"]): x for x in d if "id" in x}, [x for x in d]
        rows = [{"text": t} for t in raw.splitlines() if t.strip()]
        return {}, rows
    return {}, [{"text": t} for t in (texts or [])]


def line_for(path, i, by_id, order):
    """The clip's line in the script: by id; by position only in a script without ids. None when no id fits,
    since the line at the same position would score the clip against other words."""
    lid = line_id(path, by_id)
    if lid is not None:
        return by_id[lid]
    if len(order) == 1:
        return order[0]
    if by_id:
        return None
    return order[i] if i < len(order) else {}


NO_LINE = "no id in the script fits this name; want <voice>_<id>_t<take>"


def voiced_seconds(pcm, sr):
    """Seconds of 50 ms frames within 30 dB of the loudest one, as measure_level counts speech."""
    dbs = [db(f) for f in frame_rms(pcm, sr)]
    top = max(dbs) if dbs else -180
    return sum(1 for d in dbs if d > top - 30) * 0.05


def load_asr(path):
    if not path:
        return {}
    d = json.loads(Path(path).read_text(encoding="utf-8"))
    return {Path(k).stem: v for k, v in d.items()}


def make_transcriber(model, lang=None):
    """faster-whisper on CPU, int8. Optional: imported only here. Returns path -> {text, language, ...}.
    Tests replace this function, so no model is downloaded. `model` "cohere" and "cohere-nano" pick
    cohere_transcriber."""
    if model.lower() == "cohere-nano":
        return cohere_transcriber(lang, nano=True)
    if model.lower() == "cohere":
        return cohere_transcriber(lang)
    if model.lower().startswith("cohere"):
        die("--model %r is unknown: use cohere (GPU) or cohere-nano (CPU)" % model)
    try:
        from faster_whisper import WhisperModel
    except ImportError:
        die("--transcribe needs faster-whisper: pip install faster-whisper (then `vw.py setup --asr`)")
    m = WhisperModel(model, device="cpu", compute_type="int8")

    def run(path):
        import numpy  # faster-whisper depends on it; our own 16 kHz read avoids PyAV version mismatches
        pcm, _ = read_pcm(path, 16000)
        segs, info = m.transcribe(numpy.asarray(pcm, dtype=numpy.float32) / 32768.0, beam_size=5)
        segs = list(segs)
        lp = [s.avg_logprob for s in segs]
        return {"text": " ".join(s.text.strip() for s in segs), "language": info.language,
                "language_probability": round(float(info.language_probability), 3),
                "avg_logprob": round(sum(lp) / len(lp), 3) if lp else None}
    return run


# harvestwright: coherelabs-cohere-transcribe-2.0 https://huggingface.co/CohereLabs/cohere-transcribe-2.0 model - 2026-12-17
# (Apache-2.0 weights; written from the card's documented transformers calls). Optional GPU backend for `words`.
# cohere-nano, 2026-12-21: the 450M sibling, https://huggingface.co/CohereLabs/cohere-transcribe-2.0-nano, on CPU.
COHERE_ASR = "CohereLabs/cohere-transcribe-2.0"
COHERE_LANGS = {"ar", "de", "el", "en", "es", "fr", "it", "ja", "ko", "nl", "pl", "pt", "vi", "zh"}


def cohere_transcriber(lang=None, nano=False):
    """Cohere Transcribe 2.0 through transformers (5.27 or newer), on CUDA in bf16 when present (about 4.1 GB),
    else CPU. With nano, the 450M model, always on CPU so it never competes for a busy GPU. Either gives no language probability or log-prob, so WRONGLANG and the low-confidence UNSCORED need
    faster-whisper; with --lang it transcribes in that language. Returns path -> {text}."""
    code = (lang or "").lower().replace("_", "-").split("-")[0] or None
    flag = "cohere-nano" if nano else "cohere"
    if code and code not in COHERE_LANGS:
        die("--model %s knows %s, not %r; use faster-whisper for it" % (flag, " ".join(sorted(COHERE_LANGS)), lang))
    try:
        import numpy
        import torch
        from transformers import AutoModelForSpeechSeq2Seq, AutoProcessor
    except ImportError:
        die("--model %s needs torch and transformers 5.27+: pip install torch transformers accelerate" % flag)
    cuda = torch.cuda.is_available() and not nano
    name = COHERE_ASR + ("-nano" if nano else "")
    proc = AutoProcessor.from_pretrained(name)
    m = AutoModelForSpeechSeq2Seq.from_pretrained(name, device_map="cuda" if cuda else "cpu",
                                                  dtype=torch.bfloat16 if cuda else torch.float32, use_kernels=False)

    def run(path):
        pcm, _ = read_pcm(path, 16000)
        audio = numpy.asarray(pcm, dtype=numpy.float32) / 32768.0
        inp = proc.apply_transcription_request(audio, language=code).to(m.device, dtype=m.dtype)
        with torch.inference_mode():
            out = m.generate(**inp)
        text = proc.decode(out, skip_special_tokens=True, audio_chunk_index=inp["audio_chunk_index"])[0]
        return {"text": text.strip()}
    return run


def word_lists(ref, hyp):
    """Skipped, inserted and repeated words, and substitutions, from a difflib alignment."""
    import difflib
    out = {"skipped": [], "inserted": [], "repeated": [], "substituted": []}
    for op, i1, i2, j1, j2 in difflib.SequenceMatcher(None, ref, hyp, autojunk=False).get_opcodes():
        if op == "delete":
            out["skipped"] += ref[i1:i2]
        elif op == "replace":
            out["substituted"].append("%s>%s" % (" ".join(ref[i1:i2]), " ".join(hyp[j1:j2])))
        elif op == "insert":
            for j in range(j1, j2):
                w = hyp[j]
                near = hyp[max(0, j - 2):j] + hyp[j + 1:j + 3] + ref[max(0, i1 - 1):i1 + 1]
                out["repeated" if w in near else "inserted"].append(w)
    return out


NUMBER_WORDS = frozenset(w for n in ONES + TENS[2:] + BIG for w in (n, ORDINAL.get(n, n + "th")))
# norm_words drops apostrophes, so "don't" arrives here as "dont".
NEGATIONS = frozenset(("no not never neither nor without cannot nobody nothing none nowhere dont doesnt didnt cant "
                       "couldnt wont wouldnt shouldnt isnt arent wasnt werent hasnt havent hadnt mustnt neednt shant "
                       "aint mightnt").split())
SAME_SOUND = {"one": ("won",), "two": ("to", "too"), "four": ("for", "fore"), "eight": ("ate",),
              "fourth": ("forth",)}


def phrase_count(tokens, phrase):
    n = len(phrase)
    return sum(tokens[i:i + n] == phrase for i in range(len(tokens) - n + 1))


def number_runs(tokens):
    """The numbers of a line in order, each run of number words as one phrase ("five point one nine")."""
    out, run = [], []
    for i, w in enumerate(tokens + [""]):
        number = w in NUMBER_WORDS or any(c.isdigit() for c in w)
        if number or w == "point" and run and tokens[i + 1:i + 2] and tokens[i + 1] in NUMBER_WORDS:
            run.append(w)
        elif run:
            out.append(" ".join(run))
            run = []
    return out


def same_order(ref, hyp):
    """Whether the number words come in the same order. A word that only sounds like a number (to, for) may stand
    for one or for itself. The point of a decimal and the oh of five oh five are
    part of the number."""
    sounds = {v: k for k, vs in SAME_SOUND.items() for v in vs}

    def numbers(t):
        def like(w):
            return w in NUMBER_WORDS or w in sounds or any(c.isdigit() for c in w)

        out = []
        for p, w, n in zip([""] + t, t, t[1:] + [""]):
            if like(w):
                out.append((sounds.get(w, w), w in sounds))
            elif w in ("point", "oh") and like(p) and like(n):
                out.append(("zero" if w == "oh" else w, p in sounds or n in sounds))
        return out

    a, b = numbers(ref), numbers(hyp)
    ok = {(0, 0)}
    for i in range(len(a) + 1):
        for j in range(len(b) + 1):
            if (i and a[i - 1][1] and (i - 1, j) in ok or j and b[j - 1][1] and (i, j - 1) in ok
                    or i and j and a[i - 1][0] == b[j - 1][0] and (i - 1, j - 1) in ok):
                ok.add((i, j))
    return (len(a), len(b)) in ok


def critical_words(ref, hyp, terms=(), auto=True):
    """Words that carry the meaning, counted in the script and in the transcript: listed terms (names, places),
    and with auto every number and the count of negations. Returns the mismatches as {term, kind, want, heard}.
    Terms and negations are counted, not aligned: one that moved inside the line still matches. Numbers must also come
    in the same order, so 5.19 is not 5.91 and "12 archers, 9 riders" is not "9 archers, 12 riders". Idea from the speech scoring of
    Minutes (MIT), which counts such phrases beside WER because one of them can flip a line that WER passes.
    Unlike it, numbers are compared as spoken ("12" is "twelve"), "do not" matches "don't", and a number that
    sounds like another word (two, to) matches that word, since no ear or ASR can tell them apart."""
    out = []

    def add(term, kind, want, heard):
        if want != heard:
            out.append({"term": term, "kind": kind, "want": want, "heard": heard})

    seen = set()
    for t in terms or ():
        # a listed "5.30" or "105" as the line has it: five thirty, one hundred and five
        ways = [x if isinstance(x, list) else [[x]] for x in spoken_items(t)]
        ways = [sum(w, []) for w in itertools.islice(itertools.product(*ways), 200)]
        ph = next((w for w in sorted(ways, key=len, reverse=True) if phrase_count(ref, w)), ways[0])
        if ph and tuple(ph) not in seen:
            seen.add(tuple(ph))
            owned = ph[:-1] + [ph[-1] + "s"]
            if not phrase_count(ref, ph) and phrase_count(ref, owned):
                ph = owned  # the script holds the possessive: norm_words turns "Riley's" into "rileys"
            add(" ".join(ph), "term", phrase_count(ref, ph), phrase_count(hyp, ph))
    if auto:
        add("negation", "negation", sum(w in NEGATIONS for w in ref), sum(w in NEGATIONS for w in hyp))
        for w in sorted(set(ref) | set(hyp)):
            if (w in NUMBER_WORDS or any(c.isdigit() for c in w)) and (w,) not in seen:
                same = (w,) + SAME_SOUND.get(w, ())
                add(w, "number", sum(x in same for x in ref), sum(x in same for x in hyp))
        if not any(c["kind"] == "number" for c in out) and not same_order(ref, hyp):
            r, h = number_runs(ref), number_runs(hyp)
            for run in dict.fromkeys(r + h):
                add(run, "number", r.count(run), h.count(run))
            if sorted(r) == sorted(h):
                add("order of " + ", ".join(r), "number", 1, 0)
    return out


def critical_text(crit):
    return ", ".join("%s %d>%d" % (c["term"], c["want"], c["heard"]) for c in crit)


def word_row(path, line, asr, cap, chars, lang=None, critical=True, terms=()):
    """One clip against its script line. VALL-E (arXiv 2301.02111) names skipped and repeated words as the
    sampling fault; the counts and lists say which."""
    pcm, sr = read_pcm(path)
    text = line.get("text", "")
    words = len(norm_words(text))
    secs = len(pcm) / sr
    sp = speech_seconds(pcm, sr)
    vs = voiced_seconds(pcm, sr) if not no_speech(sp) else 0
    row = {"file": str(path), "words": words, "seconds": round(secs, 2), "speech_s": sp,
           "s_per_word": round(secs / words, 2) if words else None,
           "chars_per_voiced_s": round(len("".join(norm_words(text))) / vs, 2) if vs and text else None}
    hyp = asr.get(Path(path).stem)
    if no_speech(sp) and text:
        # Nothing was said, so every word is missing; an ASR transcript of silence is an invention, kept apart.
        chars = chars or is_cjk(text)
        r = norm_words(text)
        r = list("".join(r)) if chars else r
        row.update({"cer" if chars else "wer": 1.0, "sub": 0, "del": len(r), "ins": 0, "transcript": "",
                    "no_speech": True, "status": "CHECK", "skipped": r, "inserted": [], "repeated": [],
                    "substituted": []})
        if hyp is not None:
            row["asr_ignored"] = hyp.get("text", "") if isinstance(hyp, dict) else hyp
        return row
    if hyp is None:
        row["status"] = "NO-ASR"
        return row
    info = hyp if isinstance(hyp, dict) else {"text": hyp}
    hyp = info.get("text", "")
    chars = chars or is_cjk(text)
    rate, s, dl, i = error_rate(text, hyp, chars)
    row.update({"cer" if chars else "wer": round(rate, 3), "sub": s, "del": dl, "ins": i, "transcript": hyp})
    r, h = pair_words(text, hyp)
    if chars:
        r, h = list("".join(r)), list("".join(h))
    row.update(word_lists(r, h))
    crit = []
    if critical and not chars:
        # Numbers and negations are English lists; listed terms are checked in any language.
        own = line.get("critical") or []
        own = [own] if isinstance(own, str) else own
        if not isinstance(own, (list, tuple)) or not all(isinstance(t, str) for t in own):
            die("`critical` in the line list must be a list of words or phrases, got %r" % (own,))
        english = (lang or "en").lower().replace("_", "-").split("-")[0] == "en"
        crit = critical_words(r, h, list(own) + list(terms or []), auto=english)
        row["critical"] = crit
    det, prob = info.get("language"), info.get("language_probability")
    if det:
        row.update({"language": det, "language_probability": prob})
    alp = info.get("avg_logprob")
    if lang and det and det != lang and (prob or 0) >= T["wrong_lang_prob"]:
        row["status"] = "WRONGLANG"
    elif not text or secs < T["asr_min_s"] or (alp is not None and alp < T["asr_min_logprob"]):
        row["status"] = "UNSCORED"
    else:
        row["status"] = "PASS" if rate <= cap and not crit else "CHECK"
    return row


def cmd_say(a):
    """Spoken form of technical notation (big-O, ratios, units, ranges, versions) for the engine's `say` field."""
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    from speakable import speakable, leftovers
    if a.lines:
        f = Path(a.lines)
        if f.suffix.lower() != ".json":
            die("say --lines rewrites a .json line list, not %s" % f.name)
        rows = json.loads(f.read_text(encoding="utf-8"))
        bad = 0
        for r in rows:
            if not a.check and (a.force or not r.get("say")):
                r["say"] = speakable(r.get("text", ""))
            left = leftovers(r.get("say") or r.get("text", ""))
            if left:
                bad += 1
                print("%s: still reads badly: %s" % (r.get("id", "?"), " ".join(left)))
        if not a.check:
            write_lf(f, json.dumps(rows, indent=2, ensure_ascii=False) + "\n")
        print("%d lines, %d with notation left" % (len(rows), bad))
        return 1 if (a.check and bad) else 0
    text = " ".join(a.text)
    out = speakable(text)
    print(out)
    if a.check:
        from speakable import overlaps
        found = leftovers(text)
        print("notation in input: " + (" | ".join(found) if found else "none"))
        for r1, f1, r2, f2 in overlaps(text):
            print("overlap: %s '%s' and %s '%s'" % (r1, f1, r2, f2))
        after = leftovers(out)
        print("left after say: " + (" | ".join(after) if after else "none"))
        return 1 if found else 0
    left = leftovers(out)
    if left:
        print("notation left: " + " ".join(left), file=sys.stderr)
    return 0


def cmd_words(a):
    """Intelligibility: an ASR transcript against the script, per clip. Without transcripts, pace only."""
    by_id, order = load_lines(a.text)
    asr = load_asr(a.asr)
    tr = make_transcriber(a.model, a.lang) if a.transcribe and not a.asr else None
    cap = T["wer_warn"] if a.max is None else a.max
    bad = 0
    for i, p in enumerate(a.clips):
        line = line_for(p, i, by_id, order)
        if line is None:
            bad += 1
            print(json.dumps({"file": str(p), "status": "NO-LINE"}) if a.json else "NO-LINE %s  %s" % (p, NO_LINE))
            continue
        if tr and not no_speech(speech_seconds(*read_pcm(p))):
            asr[Path(p).stem] = tr(p)
        r = word_row(p, line, asr, cap, a.cer, a.lang, not a.no_critical, a.critical)
        bad += r["status"] in ("CHECK", "WRONGLANG")
        if a.json:
            print(json.dumps(r, ensure_ascii=False))
        else:
            k = "cer" if "cer" in r else "wer"
            err = ("%s %.3f sub %d del %d ins %d" % (k, r[k], r["sub"], r["del"], r["ins"])) if k in r else "no transcript"
            if r.get("no_speech"):
                err = "no speech: %s s above %s dBFS, %s %.3f" % (r["speech_s"], T["speech_floor_db"], k, r[k])
                if r.get("asr_ignored"):
                    err += " (ASR heard '%s' in it: ignored)" % r["asr_ignored"]
            for n in ("skipped", "repeated", "inserted"):
                if r.get(n):
                    err += " %s: %s" % (n, " ".join(r[n]))
            if r.get("critical"):
                err += " critical (script>heard): %s" % critical_text(r["critical"])
            if r.get("language"):
                err += " lang %s %.2f" % (r["language"], r["language_probability"] or 0)
            print("%s %s  %s s/word %s  %s" % (r["status"], p, err, r["s_per_word"], "cps %s" % r["chars_per_voiced_s"]))
    return 1 if bad else 0


HARD = ("no speech", "clipping", "noise floor", "level jump", "tail", "steady tone")


def soft_embedder():
    np = need_numpy()
    try:
        import onnxruntime as ort
    except ImportError:
        return None
    if np is None or not model_path().is_file():
        return None
    return np, ort.InferenceSession(str(model_path()), providers=["CPUExecutionProvider"])


def fit(seconds, target, tol):
    """Duration gate. IndexTTS2 (arXiv 2506.21619) renders to a target length; this checks a take fits one."""
    if not target:
        return None, ""
    off = (seconds - target) / target
    if abs(off) <= tol:
        return "fits", ""
    if off > 0:
        return "too long", "trim pauses, or retake faster or with a target length"
    return "too short", "retake slower, or pad a pause at a turn"


def cmd_takes(a):
    """Best of N per line. Llasa (arXiv 2502.04128): gate on hard checks first, then rank by speaker similarity,
    since searching on one score alone drags others down; a person listens to the top takes last.
    E2 TTS (arXiv 2406.18009) and F5-TTS (arXiv 2410.06885): score several seeds, and filter alignment
    failures before ranking, since ranking cannot rescue them."""
    f, d = load(a.bible)
    v = next((x for x in d["voices"] if voice_id(x) == a.voice), None)
    if not v:
        die("no voice %s" % a.voice)
    by_id, order = load_lines(a.text)
    targets = load_lines([a.targets])[0] if a.targets else {}
    asr = load_asr(a.asr)
    groups = {}
    for i, p in enumerate(a.takes):
        lid = line_id(p, by_id) or line_id(p, targets)
        groups.setdefault(lid or (clip_key(p)[1] if clip_key(p)[2] is not None else "line"), []).append((i, p))
    ctx, ref = None, None
    refs = voice_clips(f, v)
    if refs and not a.no_sim:
        ctx = soft_embedder()
        if ctx:
            ref = centroid(refs, ctx)
    out = []
    for lid, items in groups.items():
        rows = []
        for i, p in items:
            line = line_for(p, i, by_id, order)
            r = word_row(p, line or {}, asr, a.max, False, critical=not a.no_critical)
            pcm, sr = read_pcm(p)
            m = measure_clip(pcm, sr)
            e, w = judge(m)
            r["drop"] = ["measure: " + x for x in e + w if x.startswith(HARD)]
            r["listen"] = [x for x in w if not x.startswith(HARD)]
            if line is None:
                r["drop"].append(NO_LINE)
            if r.get("status") == "CHECK" and not r.get("no_speech"):
                if r["wer"] > a.max:
                    r["drop"].append("wer %.3f over %.2f" % (r["wer"], a.max))
                if r.get("critical"):
                    r["drop"].append("critical words (script>heard): %s" % critical_text(r["critical"]))
            target = a.target_s or targets.get(line_id(p, targets), {}).get("target_s") or (line or {}).get("target_s")
            r["fit"], hint = fit(r["seconds"], target, a.tol)
            if r["fit"] not in (None, "fits"):
                r["drop"].append("%s for %.2f s: %s" % (r["fit"], target, hint))
            rows.append(r)
        if not asr:
            cps = sorted(r["chars_per_voiced_s"] for r in rows if r["chars_per_voiced_s"])
            if len(cps) >= 3:
                med = cps[len(cps) // 2]
                for r in rows:
                    c = r["chars_per_voiced_s"]
                    if c and abs(c - med) / med > a.band:
                        r["drop"].append("pace %.1f chars/s vs median %.1f: likely skip or repeat" % (c, med))
        live = [r for r in rows if not r["drop"]]
        if ctx and live:
            for r, e in zip(live, embed([r["file"] for r in live], ctx)):
                r["sim"] = round(float(ctx[0].dot(ref, e)), 3)
        live.sort(key=lambda r: (-r.get("sim", 0), r.get("wer", 0), abs(r["seconds"] - (a.target_s or 0))))
        out.append({"line": lid, "kept": [r["file"] for r in live[:a.keep]], "takes": rows})
    if a.json:
        print(json.dumps({"voice": a.voice, "lines": out, "keep": [k for g in out for k in g["kept"]]}, indent=1))
    else:
        for g in out:
            print("line %s: %d takes, keep %s" % (g["line"], len(g["takes"]), ", ".join(g["kept"]) or "none: retake"))
            for r in g["takes"]:
                tag = "DROP" if r["drop"] else "KEEP" if r["file"] in g["kept"] else "ok"
                extra = " sim %.3f" % r["sim"] if "sim" in r else ""
                print("  %s %s %.2f s%s %s" % (tag, r["file"], r["seconds"], extra, "; ".join(r["drop"] + r["listen"])))
        print("ranked, not judged: listen to the kept takes before picking (`vw.py review --takes`)")
    return 0 if all(g["kept"] for g in out) else 1


def quiet_point(pcm, sr, t, reach=0.15):
    """Sample index of the quietest 10 ms frame within reach seconds of t. Voicebox (arXiv 2306.15687) edits
    a span with its context; without an infill model, a cut at a quiet frame is the plain-DSP stand-in."""
    n = max(1, sr // 100)
    c = int(t * sr)
    best, at = None, min(max(0, c), len(pcm))
    for s in range(max(0, c - int(reach * sr)), min(len(pcm) - n, c + int(reach * sr)) + 1, n // 2 or 1):
        e = sum(x * x for x in pcm[s:s + n])
        k = (e, abs(s + n // 2 - c))
        if best is None or k < best:
            best, at = k, s + n // 2
    return at


def speech_rms(pcm, sr):
    m = measure_level(pcm, sr) if len(pcm) else {}
    return m.get("speech_rms_db", -180.0)


def span(s):
    a, _, b = s.partition("-")
    return float(a), float(b)


def cmd_splice(a):
    """Replace a span of a take with a patch in the same voice: cuts snapped to quiet frames, a short crossfade,
    the patch level-matched. Voicebox (arXiv 2306.15687) content editing, done as DSP."""
    take, sr = read_pcm(a.take)
    patch, _ = read_pcm(a.patch, sr)
    t0, t1 = span(a.at)
    c0, c1 = quiet_point(take, sr, t0), quiet_point(take, sr, t1)
    if c1 <= c0:
        die("span %s is empty after snapping" % a.at)
    if a.patch_at:
        p0, p1 = span(a.patch_at)
        q0, q1 = quiet_point(patch, sr, p0), quiet_point(patch, sr, p1)
    else:
        q0, q1 = 0, len(patch)
    piece = list(patch[q0:q1])
    rest = take[:c0] + take[c1:]
    gain = speech_rms(rest, sr) - speech_rms(array.array("h", [int(x) for x in piece]), sr)
    if abs(gain) > 40:
        gain = 0.0
    g = 10 ** (gain / 20)
    piece = [x * g for x in piece]
    xf = max(2, int(sr * a.fade_ms / 1000))
    left, right = [float(x) for x in take[:c0]], [float(x) for x in take[c1:]]
    for k in range(min(xf, len(left), len(piece))):
        w = k / xf
        left[len(left) - 1 - k] *= w
        piece[k] *= w
    for k in range(min(xf, len(right), len(piece))):
        w = k / xf
        right[k] *= w
        piece[len(piece) - 1 - k] *= w
    out = array.array("h", [max(-32768, min(32767, int(round(x)))) for x in left + piece + right])
    if sys.byteorder == "big":
        out.byteswap()
    Path(a.out).parent.mkdir(parents=True, exist_ok=True)
    with wave.open(a.out, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(sr)
        w.writeframes(out.tobytes())
    if sys.byteorder == "big":
        out.byteswap()
    n = max(1, sr // 100)
    jumps = []
    for s in (len(left), len(left) + len(piece)):
        lo = db(math.sqrt(sum(x * x for x in out[max(0, s - n):s]) / n) / 32768) if s else -180
        hi = db(math.sqrt(sum(x * x for x in out[s:s + n]) / n) / 32768) if s < len(out) else -180
        jumps.append(0.0 if min(lo, hi) < -60 else round(abs(hi - lo), 1))  # a cut at a pause has no seam
    after = speech_rms(array.array("h", [max(-32768, min(32767, int(x))) for x in piece]), sr)
    level = round(after - speech_rms(rest, sr), 1)
    print("%s: cut %.3f-%.3f s, patch %.3f-%.3f s, gain %+.1f dB, patch level %+.1f dB vs take, seam jumps %s dB" % (
        a.out, c0 / sr, c1 / sr, q0 / sr, q1 / sr, gain, level, " / ".join(str(j) for j in jumps)))
    bad = [j for j in jumps if j > T["jump_db"]]
    if bad or abs(level) > 1.0:
        print("CHECK listen at the seams; then run `vw.py line` and `vw.py measure` on %s" % a.out)
        return 1
    print("ok; run `vw.py line` and `vw.py measure` on %s, then listen" % a.out)
    return 0


def main(argv=None):
    ap = argparse.ArgumentParser(prog="vw.py", description=__doc__)
    ap.add_argument("--version", action="version", version=VERSION)
    sp = ap.add_subparsers(dest="cmd", required=True)
    s = sp.add_parser("setup", help="download the speaker model")
    s.add_argument("--asr", nargs="?", const="small", help="also fetch a faster-whisper model (default small)")
    s.set_defaults(fn=cmd_setup)
    s = sp.add_parser("init", help="new bible")
    s.add_argument("path")
    s.set_defaults(fn=cmd_init)
    s = sp.add_parser("add", help="add a voice from a JSON file, hashing its references")
    s.add_argument("bible")
    s.add_argument("voice_json")
    s.set_defaults(fn=cmd_add)
    s = sp.add_parser("validate", help="can every voice be rebuilt from disk")
    s.add_argument("bible")
    s.set_defaults(fn=cmd_validate)
    s = sp.add_parser("migrate", help="upgrade a cinewright voices.json in place")
    s.add_argument("bible")
    s.add_argument("--dry-run", action="store_true")
    s.set_defaults(fn=cmd_migrate)
    s = sp.add_parser("card", help="print one voice")
    s.add_argument("bible")
    s.add_argument("voice")
    s.set_defaults(fn=cmd_card)
    s = sp.add_parser("measure", help="level, noise, clipping, jumps, tail, sibilance, tones, pitch")
    s.add_argument("files", nargs="+")
    s.add_argument("--json", action="store_true")
    s.set_defaults(fn=cmd_measure)
    s = sp.add_parser("cast", help="every pair in a cast")
    s.add_argument("bible", nargs="?")
    s.add_argument("--clips", nargs="+")
    s.set_defaults(fn=cmd_cast)
    s = sp.add_parser("library", help="a new voice against other bibles and stock folders")
    s.add_argument("clip", nargs="+")
    s.add_argument("--against", nargs="+", required=True)
    s.add_argument("--top", type=int, default=5)
    s.set_defaults(fn=cmd_library)
    s = sp.add_parser("line", help="new lines against a voice's references")
    s.add_argument("bible")
    s.add_argument("voice")
    s.add_argument("lines", nargs="+")
    s.set_defaults(fn=cmd_line)
    s = sp.add_parser("finish", help="trim and level for a destination")
    s.add_argument("input")
    s.add_argument("out")
    s.add_argument("--dest", required=True)
    s.add_argument("--short", action="store_true", help="for clips under about 3 s")
    s.set_defaults(fn=cmd_finish)
    s = sp.add_parser("say", help="spoken form of notation (O(n), 8:1, 5 kg, 26x, v2.1) for the say field")
    s.add_argument("text", nargs="*")
    s.add_argument("--lines", help="line list JSON: fill each missing `say` from `text`")
    s.add_argument("--force", action="store_true", help="with --lines, rewrite `say` even where set")
    s.add_argument("--check", action="store_true", help="only report notation left; exit 1 if any")
    s.set_defaults(fn=cmd_say)
    s = sp.add_parser("words", help="WER or CER of ASR transcripts against the script, and pace")
    s.add_argument("clips", nargs="+")
    s.add_argument("--text", nargs="+", required=True, help="lines, a text file, or a line list (.json, .csv, .tsv)")
    s.add_argument("--asr", help="transcripts.json: clip name -> transcript")
    s.add_argument("--max", type=float, help="error cap for PASS (default wer_warn 0.15, starter value)")
    s.add_argument("--cer", action="store_true", help="characters instead of words (automatic for CJK text)")
    s.add_argument("--transcribe", action="store_true", help="transcribe with faster-whisper or --model cohere-nano or cohere (optional dependencies)")
    s.add_argument("--model", default="small", help="faster-whisper model: tiny, base, small, ...; cohere-nano (Cohere Transcribe 2 Nano, CPU, 14 languages); or cohere (the 2.1B model, GPU)")
    s.add_argument("--lang", help="expected language code, e.g. en; another detected language is WRONGLANG")
    s.add_argument("--critical", nargs="+", default=[], metavar="TERM",
                   help="names or terms that must be heard as often as written, in every line "
                        "(per line: a `critical` list in the line list)")
    s.add_argument("--no-critical", action="store_true",
                   help="WER only: a wrong number, negation or listed term under the cap stays PASS")
    s.add_argument("--json", action="store_true")
    s.set_defaults(fn=cmd_words)
    s = sp.add_parser("takes", help="gate and rank takes of each line, keep the best for a listen")
    s.add_argument("bible")
    s.add_argument("voice")
    s.add_argument("takes", nargs="+")
    s.add_argument("--text", nargs="+", default=[], help="lines, a text file, or a line list (.json, .csv, .tsv)")
    s.add_argument("--asr")
    s.add_argument("--max", type=float, default=0.05)
    s.add_argument("--band", type=float, default=0.2, help="pace band around the median without transcripts")
    s.add_argument("--no-critical", action="store_true", help="do not drop a take for a wrong number, negation or listed term")
    s.add_argument("--target-s", type=float, help="target length in seconds for every line")
    s.add_argument("--targets", help="line list with id and target_s")
    s.add_argument("--tol", type=float, default=0.1)
    s.add_argument("--keep", type=int, default=2)
    s.add_argument("--no-sim", action="store_true", help="skip speaker similarity")
    s.add_argument("--json", action="store_true")
    s.set_defaults(fn=cmd_takes)
    s = sp.add_parser("splice", help="patch a span of a take with a regenerated phrase")
    s.add_argument("take")
    s.add_argument("patch")
    s.add_argument("--at", required=True, help="seconds in the take, start-end")
    s.add_argument("--patch-at", help="seconds in the patch, start-end (default: all of it)")
    s.add_argument("--fade-ms", type=float, default=10.0)
    s.add_argument("--out", required=True)
    s.set_defaults(fn=cmd_splice)
    s = sp.add_parser("review", help="join a batch into one review clip")
    s.add_argument("files", nargs="*")
    s.add_argument("--takes", help="a `takes --json` file: add its kept takes")
    s.add_argument("--out", required=True)
    s.set_defaults(fn=cmd_review)
    a = ap.parse_args(argv)
    return a.fn(a) or 0


if __name__ == "__main__":
    sys.exit(main())
