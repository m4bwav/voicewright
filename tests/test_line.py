"""The line check: the nearest voice in the bible decides first, then the floor. The decision itself needs no numpy."""
import contextlib
import io
import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "skills" / "voicewright" / "scripts"))
import vw  # noqa: E402

try:
    import numpy as np
except ImportError:
    np = None


class Verdict(unittest.TestCase):
    def test_a_nearer_voice_is_drift_even_over_the_floor(self):
        tag, why = vw.line_verdict(0.60, {"maid": 0.30, "captain": 0.61}, 0.45, 0.55)
        self.assertEqual(tag, "DRIFT")
        self.assertIn("captain", why)

    def test_a_low_line_passes_when_its_own_voice_is_nearest(self):
        self.assertEqual(vw.line_verdict(0.50, {"maid": 0.30}, 0.45, 0.55), ("ok", " LISTEN:LOW"))

    def test_under_the_bar_is_drift_whoever_is_nearest(self):
        self.assertEqual(vw.line_verdict(0.44, {"maid": 0.10}, 0.45, 0.55), ("DRIFT", ""))

    def test_a_good_line_has_no_note(self):
        self.assertEqual(vw.line_verdict(0.80, {"maid": 0.30}, 0.45, 0.55), ("ok", ""))
        self.assertEqual(vw.line_verdict(0.80, {}, 0.55, 0.55), ("ok", ""))

    def test_the_lowest_line_of_a_batch_is_a_listen_note_not_drift(self):
        sims = [0.90, 0.91, 0.89, 0.90, 0.92, 0.88, 0.90, 0.91, 0.89, 0.70]
        listen = vw.listen_bar(sims)
        self.assertTrue(0.70 < listen < 0.88, listen)
        self.assertEqual(vw.line_verdict(0.70, {"maid": 0.30}, 0.45, listen), ("ok", " LISTEN:LOW"))

    def test_a_small_batch_keeps_the_fixed_listen_mark(self):
        self.assertEqual(vw.listen_bar([0.90, 0.91, 0.89, 0.90, 0.70]), 0.55)


@unittest.skipIf(np is None, "numpy is not installed")
class Command(unittest.TestCase):
    """The command with invented vectors in place of the speaker model."""

    VEC = {"a_ref": (1, 0, 0), "b_ref": (0, 1, 0), "twin_ref": (0.9, 0.1, 0.42), "good": (0.9, 0.2, 0.38), "low": (0.5, 0.3, 0.81), "swapped": (0.5, 0.8, 0.33)}

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.d = Path(self.tmp.name)
        for n in self.VEC:
            (self.d / (n + ".wav")).write_bytes(b"x")

    def bible(self, *voices):
        d = {"schema": vw.SCHEMA, "voices": [{"id": v, "refs": [{"file": v + "_ref.wav"}]} for v in voices]}
        (self.d / "voices.json").write_text(json.dumps(d), encoding="utf-8")

    def line(self, *clips):
        def embed(paths, ctx=None):
            v = [np.array(self.VEC[Path(p).stem], dtype=float) for p in paths]
            return [x / np.linalg.norm(x) for x in v]
        out = io.StringIO()
        with mock.patch.object(vw, "embedder", lambda: (np, None)), mock.patch.object(vw, "embed", embed), \
                mock.patch.object(vw, "read_pcm", lambda p, rate=None: ([0.0] * 100, 100)), \
                mock.patch.object(vw, "measure_spectrum", lambda a, sr: {}), contextlib.redirect_stdout(out):
            code = vw.main(["line", str(self.d / "voices.json"), "a"] + [str(self.d / (c + ".wav")) for c in clips])
        return code, out.getvalue()

    def test_names_the_voice_that_is_nearer(self):
        self.bible("a", "b")
        code, out = self.line("good", "swapped")
        self.assertEqual(code, 1)
        self.assertIn("1 drift, compared with 1 other voice(s)", out)
        self.assertRegex(out, r"(?m)^DRIFT 0\.\d+ nearer to b \(0\.\d+\).*swapped\.wav$")

    def test_low_but_nearest_passes_only_with_another_voice_to_compare(self):
        self.bible("a", "b")
        code, out = self.line("low")
        self.assertEqual(code, 0, out)
        self.assertIn("LISTEN:LOW", out)
        self.bible("a")
        code, out = self.line("low")
        self.assertEqual(code, 1, out)
        self.assertIn("compared with 0 other voice(s)", out)

    def test_a_twin_is_named_and_not_compared(self):
        self.bible("a", "twin")
        code, out = self.line("good")
        self.assertEqual(code, 0, out)
        self.assertIn("not compared: twin (too close to a, run `vw.py cast`)", out)

    def test_a_voice_without_a_reference_clip_is_named(self):
        self.bible("a", "b", "ghost")
        code, out = self.line("good")
        self.assertEqual(code, 0, out)
        self.assertIn("compared with 1 other voice(s)", out)
        self.assertIn("not compared: ghost (no reference clip)", out)


if __name__ == "__main__":
    unittest.main()
