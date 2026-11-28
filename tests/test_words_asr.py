# Harvest provenance (2026-11-28): ampixa-open-tts-lb https://github.com/Ampixa/open-tts-leaderboard (Apache-2.0, ideas and settings);
# ampixa-hindi-leak https://github.com/Ampixa/hindi-leak-detector (no licence, ideas only, nothing copied). Used by `words`.
"""words --transcribe with a fake transcriber: no model download.
Harvest 2026-11-28: Ampixa open-tts-leaderboard (Apache-2.0, ideas and settings); Ampixa hindi-leak-detector (ideas only)."""
import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from test_vw import run, write, vw  # noqa: E402
from test_takes import burst_line  # noqa: E402

TEXT = "The dwarf hammered the anvil twice"
FAKE = {}


def fake(model, lang=None):
    return lambda p: FAKE[Path(p).stem]


class WordsAsr(unittest.TestCase):
    def setUp(self):
        self.t = tempfile.TemporaryDirectory()
        self.d = Path(self.t.name)
        self.old = vw.make_transcriber
        vw.make_transcriber = fake

    def tearDown(self):
        vw.make_transcriber = self.old
        self.t.cleanup()
        FAKE.clear()

    def words(self, name, hyp, *extra, short=False):
        write(self.d / (name + ".wav"), burst_line(2 if short else 6))
        FAKE[name] = hyp
        code, out = run("words", str(self.d / (name + ".wav")), "--text", TEXT, "--transcribe", "--json", *extra)
        return code, json.loads(out.splitlines()[-1])

    def test_identical_ok(self):
        code, r = self.words("a", {"text": "the dwarf hammered the anvil twice.", "language": "en", "language_probability": 0.99})
        self.assertEqual((code, r["status"], r["wer"]), (0, "PASS", 0.0))

    def test_dropped_tail_skipped(self):
        code, r = self.words("b", {"text": "the dwarf hammered the"})
        self.assertEqual((code, r["status"]), (1, "CHECK"))
        self.assertEqual(r["skipped"], ["anvil", "twice"])

    def test_repeated_and_inserted(self):
        _, r = self.words("c", {"text": "the dwarf dwarf hammered the anvil twice loudly"})
        self.assertEqual(r["repeated"], ["dwarf"])
        self.assertEqual(r["inserted"], ["loudly"])

    def test_wronglang(self):
        code, r = self.words("d", {"text": "el enano golpeo el yunque", "language": "es", "language_probability": 0.9}, "--lang", "en")
        self.assertEqual((code, r["status"]), (1, "WRONGLANG"))

    def test_short_and_low_confidence_unscored(self):
        code, r = self.words("e", {"text": "the"}, short=True)
        self.assertEqual((code, r["status"]), (0, "UNSCORED"))
        code, r = self.words("f", {"text": "mumble", "avg_logprob": -1.6})
        self.assertEqual((code, r["status"]), (0, "UNSCORED"))

    def test_normalise_numbers_cjk(self):
        self.assertEqual(vw.norm_words("Dr. Smith paid 42"), ["doctor", "smith", "paid", "forty", "two"])
        self.assertEqual(vw.error_rate("he has 3 cats", "he has three cats")[0], 0.0)
        r = vw.word_row(str(self._clip()), {"text": "你好世界"}, {"g": "你好世"}, 0.15, False)
        self.assertEqual((r["cer"], r["skipped"]), (0.25, ["界"]))

    def _clip(self):
        p = self.d / "g.wav"
        write(p, burst_line(6))
        return p

    def test_missing_dependency_message(self):
        vw.make_transcriber = self.old
        try:
            import faster_whisper  # noqa: F401
            self.skipTest("faster-whisper installed")
        except ImportError:
            pass
        write(self.d / "h.wav", burst_line(6))
        code, out = run("words", str(self.d / "h.wav"), "--text", TEXT, "--transcribe")
        self.assertIn("pip install faster-whisper", out)
        self.assertEqual(code, 2)


if __name__ == "__main__":
    unittest.main()
