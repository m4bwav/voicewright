#!/usr/bin/env python3
"""Runs every example on the wiki against a fresh clone of the released repository, in a scratch folder.
Usage: python 2026-12-22-wiki-verify.py [tag or a checkout folder]. Output goes to stdout; save it beside this file.
Audio is synthetic buzz from the repository's fixture code: good for showing output, says nothing of voice quality."""
import json, shutil, subprocess, sys, tempfile, wave
from array import array
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
REF = sys.argv[1] if len(sys.argv) > 1 else "v0.9.5"
ROOT = Path(tempfile.mkdtemp(prefix="vw-wiki-"))
if Path(REF).is_dir():
    shutil.copytree(Path(REF) / "skills", ROOT / "plugin/skills")
else:
    subprocess.run(["git", "clone", "-q", "--depth", "1", "--branch", REF, "https://github.com/m4bwav/voicewright", str(ROOT / "plugin")], check=True, capture_output=True)
SKILL = ROOT / "plugin/skills/voicewright"
GAME = ROOT / "game"
(GAME / "voices").mkdir(parents=True)
(GAME / "lines").mkdir()
BS = chr(92)
sys.path.insert(0, str(SKILL / "evals/fixtures"))
import make_fixture as fx  # noqa: E402



def talk(path, f0, formants, seed, breath=0.0, pauses=True):
    """Fixture buzz cut into phrases, so that a clip has a quiet floor like speech."""
    fx.voice(path, f0, formants, seed, noise=breath)
    if pauses:
        with wave.open(str(path), "rb") as w:
            rate, pcm = w.getframerate(), array("h", w.readframes(w.getnframes()))
        for i in range(len(pcm)):
            at = (i / rate) % 1.0  # a phrase of 0.8 s, then 0.2 s of silence, with 10 ms ramps
            pcm[i] = int(pcm[i] * max(0.0, min(1.0, at / 0.01, (0.8 - at) / 0.01)))
        with wave.open(str(path), "wb") as w:
            w.setparams((1, 2, rate, 0, "NONE", ""))
            w.writeframes(pcm.tobytes())


talk(GAME / "voices/keeper.wav", 95, [450, 1100, 2400], 5)
talk(GAME / "voices/maid.wav", 210, [800, 1900, 3000], 7, breath=0.03)
talk(GAME / "voices/captain.wav", 140, [650, 1300, 2700], 11)
talk(GAME / "voices/noisy.wav", 140, [600, 1500, 2600], 9, breath=0.05, pauses=False)
talk(GAME / "lines/keeper_01_t1.wav", 97, [455, 1110, 2390], 21)
talk(GAME / "lines/keeper_01_t2.wav", 94, [448, 1090, 2410], 22)
talk(GAME / "lines/keeper_02_t1.wav", 208, [795, 1890, 3010], 23, breath=0.03)


def voice(vid, **more):
    return {"id": vid, "character": vid, "version": 1, "sheet": {"pitch": "low", "pace": "slow bursts"},
            "refs": [{"file": "voices/%s.wav" % vid, "text": "A fixed test line.", "emotion": "neutral", "source": "designed"}],
            "engine": {"name": "voxcpm2", "model": "VoxCPM2", "model_version": "abc123", "seed": 4100},
            "rights": {"kind": "designed", "licence": "see the engine"}, **more}


for v in ("keeper", "maid", "captain"):
    (GAME / (v + ".json")).write_text(json.dumps(voice(v)), encoding="utf-8")
(GAME / "lines.json").write_text(json.dumps([
    {"id": "01", "voice": "keeper", "text": "Put the lantern down. We have 12 candles left.", "say": ""},
    {"id": "02", "voice": "keeper", "text": "The sort is O(n log n), about 26x faster.", "say": ""}]), encoding="utf-8")
(GAME / "transcripts.json").write_text(json.dumps({
    "keeper_01_t1.wav": "put the lantern down we have twelve candles left",
    "keeper_01_t2.wav": "put the lantern down we have twenty candles left"}), encoding="utf-8")


def term(section, line):
    """Run line as the page shows it; vw.py stands for the released script."""
    print("=== %s ===" % section)
    print("$ " + line)
    real = "\"%s\" \"%s\"%s" % (sys.executable, SKILL / "scripts/vw.py", line[len("vw.py"):])
    done = subprocess.run(real, shell=True, cwd=GAME, capture_output=True, text=True, encoding="utf-8", stdin=subprocess.DEVNULL, env={**__import__("os").environ, "PYTHONUTF8": "1"})
    out = done.stdout + done.stderr
    for old in (BS + BS, BS):
        out = out.replace(str(ROOT).replace(BS, old), "<scratch>")
    print(out.replace(BS + BS, "/").replace(BS, "/").rstrip())
    print("$ echo $?")
    print(done.returncode)


term("version", "vw.py --version")
term("init", "vw.py init voices.json")
term("init twice", "vw.py init voices.json")
term("add", "vw.py add voices.json keeper.json")
term("add twice", "vw.py add voices.json keeper.json")
term("validate", "vw.py validate voices.json")
term("card", "vw.py card voices.json keeper")
term("card unknown", "vw.py card voices.json nobody")
term("line, alone in the bible", "vw.py line voices.json keeper lines/keeper_01_t1.wav lines/keeper_02_t1.wav")
term("add maid", "vw.py add voices.json maid.json")
term("add captain", "vw.py add voices.json captain.json")
term("cast", "vw.py cast voices.json")
term("cast clips", "vw.py cast --clips voices/keeper.wav voices/maid.wav")
term("line", "vw.py line voices.json keeper lines/keeper_01_t1.wav lines/keeper_02_t1.wav")
term("library", "vw.py library voices/noisy.wav --against voices.json")
term("measure", "vw.py measure voices/keeper.wav voices/noisy.wav")
term("say", "vw.py say \"The sort is O(n log n), about 26x faster at 5 kg.\"")
term("say check", "vw.py say --lines lines.json --check")
term("say lines", "vw.py say --lines lines.json")
print("=== lines.json afterwards ===")
print("\n".join("%s: %s" % (x["id"], x["say"]) for x in json.loads((GAME / "lines.json").read_text(encoding="utf-8"))))
term("words", "vw.py words lines/keeper_01_t1.wav lines/keeper_01_t2.wav --text lines.json --asr transcripts.json --lang en")
term("takes", "vw.py takes voices.json keeper lines/keeper_01_t1.wav lines/keeper_01_t2.wav --text lines.json --asr transcripts.json")
term("splice", "vw.py splice lines/keeper_01_t2.wav lines/keeper_01_t1.wav --at 1.0-1.8 --patch-at 1.0-1.8 --out fixed.wav")
term("finish", "vw.py finish voices/keeper.wav keeper_game.wav --dest game")
term("finish unknown", "vw.py finish voices/keeper.wav x.wav --dest radio")
term("review", "vw.py review voices/keeper.wav voices/maid.wav --out review.wav")
# 0.9.2: digits in a transcript, the order of numbers, a take without speech
(GAME / "numbers.json").write_text(json.dumps([
    {"id": "03", "text": "In nineteen eighty-seven the third ferry cost twenty dollars."},
    {"id": "04", "text": "The code is four one eight five."}]), encoding="utf-8")
talk(GAME / "lines/keeper_03_t1.wav", 96, [452, 1105, 2395], 24)
talk(GAME / "lines/keeper_04_t1.wav", 95, [451, 1102, 2405], 25)
with wave.open(str(GAME / "lines/keeper_03_t2.wav"), "wb") as w:
    w.setparams((1, 2, 16000, 0, "NONE", ""))
    w.writeframes(array("h", [300] * 64000).tobytes())  # four seconds of a constant offset: no sound at all
(GAME / "heard.json").write_text(json.dumps({
    "keeper_03_t1.wav": "in 1987 the 3rd ferry cost $20",
    "keeper_03_t2.wav": "thank you",
    "keeper_04_t1.wav": "the code is 1485"}), encoding="utf-8")
term("words, digits", "vw.py words lines/keeper_03_t1.wav lines/keeper_03_t2.wav lines/keeper_04_t1.wav --text numbers.json --asr heard.json --lang en")
term("measure, no speech", "vw.py measure lines/keeper_03_t2.wav")
term("finish film", "vw.py finish voices/keeper.wav keeper_film.wav --dest film")
(GAME / "voices/captain.wav").unlink()
term("line, a reference is missing", "vw.py line voices.json keeper lines/keeper_01_t1.wav")
(GAME / "voices/keeper.wav").write_bytes((GAME / "voices/keeper.wav").read_bytes() + b"\0\0")
term("validate after an edit", "vw.py validate voices.json")
shutil.rmtree(ROOT, ignore_errors=True)
