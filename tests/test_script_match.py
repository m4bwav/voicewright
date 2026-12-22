"""A clip is scored against its own line of the script, or against none: never against the line that happens to share its position."""
import contextlib
import io
import json
import math
import sys
import tempfile
import unittest
import wave
from array import array
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "skills" / "voicewright" / "scripts"))
import vw  # noqa: E402
from speakable import leftovers  # noqa: E402

TWELVE, NOBODY = "We have twelve candles left.", "Nobody opened the door."


def clip(path, seconds=2.0):
    """A tone with pauses, so that the clip counts as speech and has a quiet floor."""
    a = array("h", [int(9000 * math.sin(2 * math.pi * 180 * i / 16000)) if (i // 4000) % 4 < 3 else 0 for i in range(int(seconds * 16000))])
    with wave.open(str(path), "wb") as w:
        w.setparams((1, 2, 16000, 0, "NONE", ""))
        w.writeframes(a.tobytes())


class LineId(unittest.TestCase):
    def test_id_in_the_usual_name(self):
        self.assertEqual(vw.line_id("x/keeper_01_t2.wav", {"01": 1, "02": 1}), "01")

    def test_voice_name_with_an_underscore(self):
        self.assertEqual(vw.line_id("old_keeper_02_t1.wav", {"01": 1, "02": 1}), "02")

    def test_id_that_holds_the_voice(self):
        self.assertEqual(vw.line_id("keeper_01_t2.wav", {"keeper_01": 1, "keeper_02": 1}), "keeper_01")

    def test_longest_id_wins(self):
        self.assertEqual(vw.line_id("keeper_a_01_t1.wav", {"01": 1, "a_01": 1}), "a_01")

    def test_clip_without_a_take_number(self):
        self.assertEqual(vw.line_id("maid_00.wav", {"maid_00": 1}), "maid_00")
        self.assertEqual(vw.line_id("maid_00.wav", {"00": 1}), "00")

    def test_leading_zeros(self):
        self.assertEqual(vw.line_id("keeper_01_t1.wav", {"1": 1, "11": 1}), "1")

    def test_the_take_number_is_not_an_id(self):
        self.assertIsNone(vw.line_id("keeper_07_t2.wav", {"1": 1, "2": 1}))

    def test_no_fit(self):
        self.assertIsNone(vw.line_id("keeper_07_t1.wav", {"01": 1, "02": 1}))
        self.assertIsNone(vw.line_id("keeper_07_t1.wav", {}))


class Script(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.d = Path(self.tmp.name)
        (self.d / "b.json").write_text(json.dumps({"schema": vw.SCHEMA, "voices": [{"id": "keeper", "refs": []}]}), encoding="utf-8")

    def write(self, name, text, encoding="utf-8"):
        (self.d / name).write_text(text, encoding=encoding)
        return str(self.d / name)

    def clips(self, **heard):
        for n in heard:
            clip(self.d / (n + ".wav"))
        asr = self.write("asr.json", json.dumps(heard))
        return [str(self.d / (n + ".wav")) for n in heard], asr

    def run_vw(self, *args):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            code = vw.main(list(args))
        return code, out.getvalue()

    def words(self, script, **heard):
        files, asr = self.clips(**heard)
        return self.run_vw("words", *files, "--text", script, "--asr", asr)

    def test_right_reads_pass_whatever_the_order(self):
        ids = self.write("s.json", json.dumps([{"id": "01", "text": TWELVE}, {"id": "02", "text": NOBODY}]))
        code, out = self.words(ids, old_keeper_02_t1=NOBODY, old_keeper_01_t1=TWELVE)
        self.assertEqual(code, 0, out)

    def test_a_clip_without_a_line_is_named_and_fails(self):
        ids = self.write("s.json", json.dumps([{"id": "01", "text": TWELVE}, {"id": "02", "text": NOBODY}]))
        code, out = self.words(ids, keeper_01_t1=TWELVE, keeper_07_t1="something else entirely")
        self.assertEqual(code, 1)
        self.assertRegex(out, r"(?m)^NO-LINE .*keeper_07_t1\.wav")
        self.assertNotIn("CHECK", out)

    def test_csv_and_tsv_line_lists(self):
        for name, sep, enc in (("s.csv", ",", "utf-8"), ("bom.csv", ",", "utf-8-sig"), ("s.tsv", "\t", "utf-8")):
            rows = [["id", "voice", "text"], ["01", "keeper", TWELVE], ["02", "keeper", '"' + NOBODY + '"']]
            path = self.write(name, "\n".join(sep.join(r) for r in rows) + "\n", enc)
            code, out = self.words(path, keeper_02_t1=NOBODY, keeper_01_t1=TWELVE)
            self.assertEqual(code, 0, name + "\n" + out)

    def test_csv_columns(self):
        path = self.write("s.csv", "id,text,target_s,critical\n01,Ask Zann about it.,2.5,Zann; about it\n02,Yes.,,\n")
        by_id, order = vw.load_lines([path])
        self.assertEqual(by_id["01"]["target_s"], 2.5)
        self.assertEqual(by_id["01"]["critical"], ["Zann", "about it"])
        self.assertEqual(order[1], {"id": "02", "text": "Yes."})

    def test_a_csv_without_column_names_is_refused(self):
        path = self.write("s.csv", "01,Hello there.\n02,Yes.\n")
        with self.assertRaises(SystemExit), contextlib.redirect_stderr(io.StringIO()), contextlib.redirect_stdout(io.StringIO()):
            vw.load_lines([path])

    def test_plain_lines_still_go_by_position(self):
        code, out = self.words(self.write("s.txt", TWELVE + "\n" + NOBODY + "\n"), a=TWELVE, b=NOBODY)
        self.assertEqual(code, 0, out)

    def test_one_line_takes_any_clip_name(self):
        code, out = self.words(self.write("s.json", json.dumps([{"id": "01", "text": TWELVE}])), first_try=TWELVE, second_try=TWELVE)
        self.assertEqual(code, 0, out)

    def test_targets_do_not_cost_the_text(self):
        ids = self.write("s.json", json.dumps([{"id": "01", "text": TWELVE}, {"id": "02", "text": NOBODY}]))
        targets = self.write("t.json", json.dumps({"01": {"target_s": 2.0}}))
        files, asr = self.clips(keeper_01_t1=TWELVE, keeper_01_t2="we have twenty candles left")
        code, out = self.run_vw("takes", str(self.d / "b.json"), "keeper", *files, "--text", ids, "--targets", targets, "--asr", asr, "--no-sim")
        self.assertRegex(out, r"(?m)^  KEEP .*keeper_01_t1\.wav")
        self.assertRegex(out, r"(?m)^  DROP .*keeper_01_t2\.wav.*wer")
        self.assertIn("line 01: 2 takes", out)

    def test_takes_drops_a_clip_without_a_line(self):
        ids = self.write("s.json", json.dumps([{"id": "01", "text": TWELVE}, {"id": "02", "text": NOBODY}]))
        files, asr = self.clips(keeper_01_t1=TWELVE, keeper_07_t1=TWELVE)
        code, out = self.run_vw("takes", str(self.d / "b.json"), "keeper", *files, "--text", ids, "--asr", asr, "--no-sim")
        self.assertEqual(code, 1)
        self.assertRegex(out, r"(?m)^  DROP .*keeper_07_t1\.wav.*no id in the script")
        self.assertRegex(out, r"(?m)^  KEEP .*keeper_01_t1\.wav")


class Leftovers(unittest.TestCase):
    def test_whole_notation_is_shown(self):
        self.assertEqual(leftovers("The sort is O(n log n), about 26x faster, up 12.5%."), ["O(n log n)", "26x", "12.5%"])

    def test_a_clock_time_reads_fine(self):
        self.assertEqual(leftovers("Meet at 12:30."), [])


if __name__ == "__main__":
    unittest.main()
