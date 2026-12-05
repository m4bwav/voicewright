# harvestwright: viz-tts-normalize https://github.com/Aaryan1524/Visualize tier A 2026-12-05
"""Offline tests for speakable.py and `vw.py say`."""
import contextlib
import io
import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "skills" / "voicewright" / "scripts"))
import vw  # noqa: E402
from speakable import leftovers, speakable  # noqa: E402

CASES = {
    "Lookup is O(1) and sort is O(n log n).": "Lookup is O of 1 and sort is O of n log n.",
    "Worst case O(n^2).": "Worst case O of n squared.",
    "Mix at 8:1.": "Mix at 8 to 1.",
    "It is 26× faster.": "It is 26 times faster.",
    "Pores of 5 µm.": "Pores of 5 micrometers.",
    "Rose to 101.3 kPa.": "Rose to 101.3 kilopascals.",
    "Expect 10-20 ms.": "Expect 10 to 20 milliseconds.",
    "Upgrade to v2.4.1.": "Upgrade to version 2 point 4 point 1.",
    "Keep n ≥ 3.": "Keep n at least 3.",
    "Use a 1920x1080 frame.": "Use a 1920 by 1080 frame.",
    "Weighs 1 kg.": "Weighs 1 kilogram.",
    "Up 15%.": "Up 15 percent.",
}


class Speakable(unittest.TestCase):
    def test_cases(self):
        for raw, want in CASES.items():
            self.assertEqual(speakable(raw), want)
            self.assertEqual(leftovers(speakable(raw)), [])

    def test_leaves_plain_text_and_clock_and_dates(self):
        for s in ["Meet at 12:30 today.", "Born 2026-12-05.", "The box is red.", "Hex 0x1F stays."]:
            self.assertEqual(speakable(s), s)

    def test_leftovers_flags_raw(self):
        self.assertTrue(leftovers("O(n) at 8:1 and 5 µm"))

    def test_cli_lines(self):
        with tempfile.TemporaryDirectory() as d:
            f = Path(d) / "lines.json"
            f.write_text(json.dumps([{"id": "a", "text": "26x faster"}, {"id": "b", "text": "x", "say": "kept"}]), encoding="utf-8")
            with contextlib.redirect_stdout(io.StringIO()):
                self.assertEqual(vw.main(["say", "--lines", str(f)]), 0)
            rows = json.loads(f.read_text(encoding="utf-8"))
            self.assertEqual(rows[0]["say"], "26 times faster")
            self.assertEqual(rows[1]["say"], "kept")

    def test_cli_check(self):
        with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
            self.assertEqual(vw.main(["say", "--check", "O(n)"]), 1)
            self.assertEqual(vw.main(["say", "--check", "plain"]), 0)


if __name__ == "__main__":
    unittest.main()
