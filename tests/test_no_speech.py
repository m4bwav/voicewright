# harvestwright: crunchymurmur-transcription https://github.com/a-streetcoder/crunchymurmur-transcription tier - 2026-12-14
"""No-speech gate: silence, a DC offset and low hiss are no speech in measure, words and takes, and never reach ASR.
Idea from crunchymurmur-transcription (MIT): decide no-speech before inference, so ASR cannot invent a phrase."""
import json
import random
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from test_vw import SR, run, silence, write, vw  # noqa: E402
from test_takes import burst_line  # noqa: E402

TEXT = "The dwarf hammered the anvil twice"


def offset(sec, level=8192.0):
    return [level] * int(sec * SR)


def hiss(sec, sd=10.0, seed=7):
    r = random.Random(seed)
    return [r.gauss(0, sd) for _ in range(int(sec * SR))]  # about -70 dBFS


class Gate(unittest.TestCase):
    def test_seconds(self):
        self.assertEqual(vw.speech_seconds([], SR), 0.0)
        self.assertEqual(vw.speech_seconds(silence(2), SR), 0.0)
        self.assertEqual(vw.speech_seconds(offset(2), SR), 0.0)
        self.assertEqual(vw.speech_seconds(hiss(2), SR), 0.0)
        self.assertGreater(vw.speech_seconds(burst_line(6), SR), 1.0)
        # a quiet read 30 dB down is still speech
        self.assertGreater(vw.speech_seconds([s / 31.6 for s in burst_line(6)], SR), 1.0)

    def test_measure_fails_no_speech_and_skips_pitch(self):
        with tempfile.TemporaryDirectory() as t:
            d = Path(t)
            for name, pcm in (("quiet", silence(2)), ("dc", offset(2)), ("hiss", hiss(2)), ("ok", burst_line(6))):
                write(d / (name + ".wav"), pcm)
            code, out = run("measure", *[str(d / n) for n in ("quiet.wav", "dc.wav", "hiss.wav", "ok.wav")], "--json")
            rows = {Path(r["file"]).stem: r for r in map(json.loads, out.splitlines())}
            self.assertEqual(code, 1)
            for n in ("quiet", "dc", "hiss"):
                self.assertTrue(rows[n]["errors"][0].startswith("no speech"), n)
                self.assertEqual(rows[n]["spectrum"], "skipped: no speech")
                self.assertNotIn("f0_median_hz", rows[n])
            self.assertFalse([e for e in rows["ok"]["errors"] if e.startswith("no speech")])


class Words(unittest.TestCase):
    def setUp(self):
        self.t = tempfile.TemporaryDirectory()
        self.d = Path(self.t.name)
        self.old, self.calls = vw.make_transcriber, []
        vw.make_transcriber = lambda model, lang=None: (lambda p: self.calls.append(Path(p).stem) or
                                                        {"text": "Thank you.", "avg_logprob": -0.4})

    def tearDown(self):
        vw.make_transcriber = self.old
        self.t.cleanup()

    def test_silent_clip_is_check_and_never_transcribed(self):
        write(self.d / "dw_l1_t1.wav", silence(2))
        code, out = run("words", str(self.d / "dw_l1_t1.wav"), "--text", TEXT, "--transcribe", "--json")
        r = json.loads(out.splitlines()[-1])
        self.assertEqual((code, r["status"], r["wer"], r["del"], r["no_speech"]), (1, "CHECK", 1.0, 6, True))
        self.assertEqual(self.calls, [])

    def test_hallucinated_transcript_is_ignored_not_unscored(self):
        write(self.d / "dw_l1_t1.wav", hiss(2))
        (self.d / "asr.json").write_text(json.dumps({"dw_l1_t1": {"text": "Thank you for watching.",
                                                                  "avg_logprob": -1.3}}), encoding="utf-8")
        code, out = run("words", str(self.d / "dw_l1_t1.wav"), "--text", TEXT, "--asr", str(self.d / "asr.json"))
        self.assertEqual(code, 1)
        self.assertIn("no speech", out)
        self.assertIn("ignored", out)
        self.assertNotIn("UNSCORED", out)

    def test_without_asr_too(self):
        write(self.d / "dw_l1_t1.wav", offset(2))
        code, out = run("words", str(self.d / "dw_l1_t1.wav"), "--text", TEXT)
        self.assertEqual(code, 1)
        self.assertTrue(out.startswith("CHECK"))


class Takes(unittest.TestCase):
    def test_silent_takes_drop_and_leave_the_pace_median_alone(self):
        with tempfile.TemporaryDirectory() as t:
            d = Path(t)
            (d / "voices.json").write_text(json.dumps({"schema": 1, "voices": [{"id": "dw", "refs": []}]}),
                                           encoding="utf-8")
            write(d / "dw_l1_t1.wav", burst_line(6))
            write(d / "dw_l1_t2.wav", silence(len(burst_line(6)) / SR))
            write(d / "dw_l1_t3.wav", hiss(len(burst_line(6)) / SR))
            takes = [str(p) for p in sorted(d.glob("*.wav"))]
            code, out = run("takes", str(d / "voices.json"), "dw", *takes, "--text", TEXT, "--no-sim", "--json")
            g = json.loads(out)["lines"][0]
            self.assertEqual(code, 0)
            self.assertEqual([Path(k).stem for k in g["kept"]], ["dw_l1_t1"])
            drops = {Path(r["file"]).stem: r["drop"] for r in g["takes"]}
            self.assertEqual(drops["dw_l1_t1"], [])
            for n in ("dw_l1_t2", "dw_l1_t3"):
                self.assertEqual(len(drops[n]), 1)
                self.assertTrue(drops[n][0].startswith("measure: no speech"), drops[n])


if __name__ == "__main__":
    unittest.main()
