"""words, takes and splice on synthetic stdlib audio and sample transcripts."""
import json
import math
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from test_vw import SR, run, silence, tone, write, vw  # noqa: E402


def burst_line(n, word=0.25, gap=0.12):
    """n word-like bursts with gaps, a little pitch movement so no flat-read note."""
    out = silence(0.1)
    for k in range(n):
        out += tone(word, 140 + 15 * (k % 4)) + silence(gap)
    return out


class Words(unittest.TestCase):
    def test_counts(self):
        r, s, d, i = vw.error_rate("The dwarf hammered the anvil, twice!", "the dwarf hammered the the anvil")
        self.assertEqual(s + d + i, 2)
        self.assertEqual(vw.error_rate("go now", "go go now")[1:], (0, 0, 1))
        self.assertAlmostEqual(r, 2 / 6)
        self.assertEqual(vw.error_rate("Don't stop.", "dont stop")[0], 0.0)
        self.assertEqual(vw.error_rate("cat", "cut", chars=True)[1:], (1, 0, 0))

    def test_cli_pass_check(self):
        with tempfile.TemporaryDirectory() as t:
            d = Path(t)
            write(d / "dw_l1_t1.wav", burst_line(6))
            write(d / "dw_l1_t2.wav", burst_line(6))
            (d / "asr.json").write_text(json.dumps({"dw_l1_t1.wav": "the dwarf hammered the anvil twice",
                                                     "dw_l1_t2": "dwarf hammer anvil"}), encoding="utf-8")
            code, out = run("words", str(d / "dw_l1_t1.wav"), str(d / "dw_l1_t2.wav"),
                            "--text", "The dwarf hammered the anvil, twice!", "--asr", str(d / "asr.json"), "--json")
            rows = [json.loads(x) for x in out.splitlines()]
            self.assertEqual([r["status"] for r in rows], ["PASS", "CHECK"])
            self.assertEqual(code, 1)
            code, out = run("words", str(d / "dw_l1_t1.wav"), "--text", "six words in this short line")
            self.assertIn("NO-ASR", out)
            self.assertEqual(code, 0)


class Takes(unittest.TestCase):
    def setUp(self):
        self.t = tempfile.TemporaryDirectory()
        self.d = Path(self.t.name)
        (self.d / "voices.json").write_text(json.dumps({"schema": 1, "voices": [{"id": "dw", "refs": []}]}), encoding="utf-8")

    def tearDown(self):
        self.t.cleanup()

    def takes(self, *extra):
        code, out = run("takes", str(self.d), "dw", *[str(p) for p in sorted(self.d.glob("*.wav"))], "--json", *extra)
        return code, json.loads(out)

    def test_pace_outliers_drop_without_asr(self):
        for k in (1, 2, 3):
            write(self.d / ("dw_l1_t%d.wav" % k), burst_line(8))
        write(self.d / "dw_l1_t4.wav", burst_line(5))    # skipped words: same text, less speech
        write(self.d / "dw_l1_t5.wav", burst_line(12))   # repeated words
        code, d = self.takes("--text", "one two three four five six seven eight", "--keep", "2")
        g = d["lines"][0]
        drops = {Path(r["file"]).name for r in g["takes"] if r["drop"]}
        self.assertEqual(drops, {"dw_l1_t4.wav", "dw_l1_t5.wav"})
        self.assertEqual(len(g["kept"]), 2)
        self.assertEqual(d["keep"], g["kept"])

    def test_asr_cap_and_grouping(self):
        for k in (1, 2):
            write(self.d / ("dw_l1_t%d.wav" % k), burst_line(4))
            write(self.d / ("dw_l2_t%d.wav" % k), burst_line(4))
        (self.d / "asr.json").write_text(json.dumps({
            "dw_l1_t1": "go now", "dw_l1_t2": "go go now", "dw_l2_t1": "stay", "dw_l2_t2": "stay"}), encoding="utf-8")
        (self.d / "lines.json").write_text(json.dumps([{"id": "l1", "text": "Go now."}, {"id": "l2", "text": "Stay."}]), encoding="utf-8")
        code, d = self.takes("--text", str(self.d / "lines.json"), "--asr", str(self.d / "asr.json"))
        by = {g["line"]: g for g in d["lines"]}
        self.assertEqual([Path(x).name for x in by["l1"]["kept"]], ["dw_l1_t1.wav"])
        self.assertEqual(len(by["l2"]["kept"]), 2)
        self.assertEqual(code, 0)

    def test_target_length(self):
        for k, sec in ((1, 3.6), (2, 4.5), (3, 5.4)):
            n = int(round((sec - 0.1) / 0.37))
            write(self.d / ("dw_l1_t%d.wav" % k), burst_line(n) + silence(sec - 0.1 - n * 0.37))
        code, d = self.takes("--target-s", "4.5", "--tol", "0.1", "--band", "9")
        fits = {Path(r["file"]).name: r["fit"] for r in d["lines"][0]["takes"]}
        self.assertEqual(fits, {"dw_l1_t1.wav": "too short", "dw_l1_t2.wav": "fits", "dw_l1_t3.wav": "too long"})
        self.assertEqual([Path(x).name for x in d["lines"][0]["kept"]], ["dw_l1_t2.wav"])
        (self.d / "t.json").write_text(json.dumps([{"id": "l1", "text": "x", "target_s": 3.6}]), encoding="utf-8")
        code, d = self.takes("--targets", str(self.d / "t.json"), "--band", "9")
        self.assertEqual([Path(x).name for x in d["lines"][0]["kept"]], ["dw_l1_t1.wav"])

    def test_measure_fault_drops(self):
        write(self.d / "dw_l1_t1.wav", burst_line(4))
        write(self.d / "dw_l1_t2.wav", burst_line(4) + tone(0.3, amp=32767) + silence(1.5))
        code, d = self.takes()
        drop = {Path(r["file"]).name: r["drop"] for r in d["lines"][0]["takes"]}
        self.assertFalse(drop["dw_l1_t1.wav"])
        self.assertTrue(drop["dw_l1_t2.wav"])

    def test_review_reads_kept(self):
        (self.d / "k.json").write_text(json.dumps({"keep": ["a.wav", "b.wav"]}), encoding="utf-8")

        class A:
            files = ["x.wav"]
            takes = str(self.d / "k.json")
        self.assertEqual(vw.review_files(A), ["x.wav", "a.wav", "b.wav"])


class Splice(unittest.TestCase):
    def test_patch_lands_in_gaps(self):
        with tempfile.TemporaryDirectory() as t:
            d = Path(t)
            take = tone(1.0) + silence(0.3) + tone(0.6, 200) + silence(0.3) + tone(1.0)
            patch = silence(0.1) + tone(0.7, 220, amp=3000) + silence(0.1)
            write(d / "take.wav", take)
            write(d / "patch.wav", patch)
            code, out = run("splice", str(d / "take.wav"), str(d / "patch.wav"), "--at", "1.1-2.1", "--out", str(d / "o.wav"))
            self.assertEqual(code, 0, out)
            o, sr = vw.read_pcm(d / "o.wav")
            cut = out.split("cut ")[1].split(" s")[0]
            c0, c1 = (float(x) for x in cut.split("-"))
            self.assertTrue(1.0 <= c0 <= 1.3 and 1.9 <= c1 <= 2.2, cut)
            self.assertLessEqual(abs(len(o) - (len(take) - int((c1 - c0) * SR) + len(patch))), SR // 100)
            self.assertIn("patch level +0.0", out.replace("-0.0", "+0.0"))
            jumps = [float(x) for x in out.split("seam jumps ")[1].split(" dB")[0].split(" / ")]
            self.assertTrue(all(j <= vw.T["jump_db"] for j in jumps))


if __name__ == "__main__":
    unittest.main()
