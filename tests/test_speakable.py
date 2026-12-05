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

    def test_cli_check_prints_output_and_overlaps(self):
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf), contextlib.redirect_stderr(io.StringIO()):
            self.assertEqual(vw.main(["say", "--check", "Expect 10-20 ms."]), 1)
        out = buf.getvalue().splitlines()
        self.assertEqual(out[0], "Expect 10 to 20 milliseconds.")
        self.assertIn("overlap: range '10-20' and number+unit '20 ms'", out)
        self.assertIn("left after say: none", out)

    def test_ratio_vs_clock(self):
        for raw, want in {"Mix 1:10.": "Mix 1 to 10.", "A 1:10 scale model.": "A 1 to 10 scale model.",
                          "The ratio is 1:10.": "The ratio is 1 to 10.", "1:75": "1 to 75", "1:10": "1 to 10",
                          "Scale it at 1:10.": "Scale it at 1 to 10.",
                          "At 9:15 pm.": "At 9:15 pm.", "Open 09:30 daily.": "Open 09:30 daily.",
                          "Starts at 7:45.": "Starts at 7:45."}.items():
            self.assertEqual(speakable(raw), want)
        self.assertTrue(leftovers("Mix 1:10."))
        self.assertEqual(leftovers("Meet at 12:30."), [])

    def test_unit_number_agreement(self):
        for raw, want in {"0.2 µm particles": "0.2 micrometers particles",
                          "0.2 micrometers particles": "0.2 micrometers particles",
                          "0.2 micrometer particles": "0.2 micrometers particles",
                          "1 micrometers": "1 micrometer", "1 µm": "1 micrometer", "1.0 kg": "1.0 kilogram",
                          "1.00 kg": "1.00 kilogram", "1.5 kg": "1.5 kilograms", "2 kgs": "2 kilograms",
                          "1 mph": "1 mile per hour", "1 meters per second": "1 meter per second",
                          "5 hertz": "5 hertz"}.items():
            self.assertEqual(speakable(raw), want)
            self.assertNotIn("ss ", speakable(raw) + " ")


if __name__ == "__main__":
    unittest.main()
