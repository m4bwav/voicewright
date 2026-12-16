# harvestwright: ishandutta2007-awesome-ai-meeting-notes https://github.com/ishandutta2007/Awesome-AI-Meeting-Notes tier - 2026-12-16
# (its entry https://github.com/silverstein/minutes, MIT, idea only, nothing copied). Used by `words` and `takes`.
"""Critical words: a wrong number, a lost or added negation or a missing listed name is CHECK in `words` and a drop
in `takes`, even when the error rate is under the cap."""
import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from test_vw import run, write, vw  # noqa: E402
from test_takes import burst_line  # noqa: E402

LINE = "Do not open the north gate until the third bell rings."


def crit(ref, hyp, terms=(), auto=True):
    return vw.critical_words(vw.norm_words(ref), vw.norm_words(hyp), terms, auto)


class CriticalWords(unittest.TestCase):
    def test_lost_and_added_negation(self):
        self.assertEqual(crit(LINE, "do open the north gate until the third bell rings"),
                         [{"term": "negation", "kind": "negation", "want": 1, "heard": 0}])
        self.assertEqual(crit("The bridge will hold.", "the bridge will not hold")[0]["heard"], 1)
        self.assertEqual(crit("I can't promise that.", "i can promise that")[0]["want"], 1)

    def test_spelled_out_negation_matches(self):
        self.assertEqual(crit("Don't fire yet.", "do not fire yet"), [])
        self.assertEqual(crit("We cannot stay.", "we can not stay"), [])

    def test_number_changed(self):
        got = crit("Hold for fifteen minutes.", "hold for fifty minutes")
        self.assertEqual({(c["term"], c["want"], c["heard"]) for c in got}, {("fifteen", 1, 0), ("fifty", 0, 1)})
        self.assertEqual(crit("Dock 9, bay 12.", "dock nine bay twelve"), [])
        self.assertEqual(crit("Set it to 45.", "set it to 46")[0]["kind"], "number")
        self.assertTrue(crit("Renew in Q2.", "renew in q3"))

    def test_repeated_number_counts(self):
        self.assertEqual(crit("We have twelve arrows.", "we have twelve twelve arrows"),
                         [{"term": "twelve", "kind": "number", "want": 1, "heard": 2}])

    def test_same_sound_is_not_a_fault(self):
        self.assertEqual(crit("The cure works in two days.", "the cure works in to days"), [])
        self.assertEqual(crit("Bay four is clear for it.", "bay for is clear for it"), [])
        self.assertTrue(crit("Bay four is clear for it.", "bay is clear for it"))

    def test_a_plain_slip_is_not_critical(self):
        self.assertEqual(crit(LINE, "do not open north gate until the third bell rings"), [])
        self.assertEqual(crit("I want to go home.", "i want go home"), [])

    def test_listed_terms(self):
        got = crit("Bring the Kestrel logbook to the north gate.", "bring the kestrel logbook to the north gates",
                   ["Kestrel", "north gate", "Kestrel"])
        self.assertEqual(got, [{"term": "north gate", "kind": "term", "want": 1, "heard": 0}])
        self.assertEqual(crit("Ask Maren.", "ask marin", ["Maren"], auto=False)[0]["term"], "maren")

    def test_possessive_of_a_listed_name_and_grouped_digits(self):
        self.assertTrue(crit("Riley's report is due.", "morgan's report is due", ["Riley"]))
        self.assertEqual(crit("Riley's report is due.", "rileys report is due", ["Riley"]), [])
        self.assertEqual(crit("Pay 1,500 now.", "pay 1500 now"), [])
        self.assertEqual(crit("Pay 1,500 now.", "pay fifteen hundred now")[0]["kind"], "number")
        self.assertEqual(crit("Rows 1,2 and 3.", "rows one two and three"), [])

    def test_auto_off_keeps_only_listed_terms(self):
        self.assertEqual(crit("No hay doce.", "hay trece", auto=False), [])


class WordsCritical(unittest.TestCase):
    def setUp(self):
        self.t = tempfile.TemporaryDirectory()
        self.d = Path(self.t.name)

    def tearDown(self):
        self.t.cleanup()

    def words(self, text, hyp, *extra):
        write(self.d / "dw_l1_t1.wav", burst_line(8))
        (self.d / "asr.json").write_text(json.dumps({"dw_l1_t1": hyp}), encoding="utf-8")
        code, out = run("words", str(self.d / "dw_l1_t1.wav"), "--text", text, "--asr", str(self.d / "asr.json"), *extra)
        return code, out

    def test_under_the_cap_but_meaning_flipped(self):
        hyp = "do open the north gate until the third bell rings"
        code, out = self.words(LINE, hyp, "--json")
        r = json.loads(out)
        self.assertLessEqual(r["wer"], 0.15)
        self.assertEqual((code, r["status"]), (1, "CHECK"))
        self.assertEqual(r["critical"][0]["term"], "negation")
        code, out = self.words(LINE, hyp)
        self.assertIn("critical (script>heard): negation 1>0", out)
        code, out = self.words(LINE, hyp, "--no-critical", "--json")
        self.assertEqual((code, json.loads(out)["status"]), (0, "PASS"))

    def test_plain_slip_under_the_cap_stays_pass(self):
        code, out = self.words(LINE, "do not open north gate until the third bell rings", "--json")
        r = json.loads(out)
        self.assertEqual((code, r["status"], r["critical"]), (0, "PASS", []))

    def test_terms_from_flag_and_line_list(self):
        text = "Captain Vale trusted the old map that Orrin sold us."
        hyp = "captain vale trusted the old map that orin sold us"
        code, out = self.words(text, hyp, "--json")
        self.assertEqual(json.loads(out)["status"], "PASS")
        code, out = self.words(text, hyp, "--critical", "Orrin", "--json")
        self.assertEqual((code, json.loads(out)["status"]), (1, "CHECK"))
        (self.d / "lines.json").write_text(json.dumps([{"id": "l1", "text": text, "critical": ["Orrin"]}]), encoding="utf-8")
        code, out = self.words(str(self.d / "lines.json"), hyp, "--json")
        self.assertEqual(json.loads(out)["critical"], [{"term": "orrin", "kind": "term", "want": 1, "heard": 0}])
        (self.d / "lines.json").write_text(json.dumps([{"id": "l1", "text": text, "critical": "Orrin"}]), encoding="utf-8")
        code, out = self.words(str(self.d / "lines.json"), hyp, "--json")  # one term as a bare string
        self.assertEqual(json.loads(out)["status"], "CHECK")
        (self.d / "lines.json").write_text(json.dumps([{"id": "l1", "text": text, "critical": 5}]), encoding="utf-8")
        code, out = self.words(str(self.d / "lines.json"), hyp, "--json")
        self.assertEqual(code, 2)
        self.assertIn("critical", out)
        self.assertNotIn("Traceback", out)

    def test_language_code_case_and_region(self):
        for lang in ("EN", "en-US"):
            code, out = self.words(LINE, "do open the north gate until the third bell rings", "--lang", lang, "--json")
            self.assertEqual(json.loads(out)["critical"][0]["kind"], "negation", lang)

    def test_other_language_checks_listed_terms_only(self):
        text = "No abras la puerta norte hasta la tercera campana, Maren."
        code, out = self.words(text, "abras la puerta norte hasta la tercera campana maren", "--lang", "es", "--json")
        self.assertEqual(json.loads(out)["critical"], [])
        code, out = self.words(text, "no abras la puerta norte hasta la tercera campana marin", "--lang", "es",
                               "--critical", "Maren", "--json")
        self.assertEqual(json.loads(out)["status"], "CHECK")

    def test_characters_are_left_alone(self):
        code, out = self.words("今日は十二時に門を開けない", "今日は十二時に門を開けない", "--json")
        self.assertNotIn("critical", json.loads(out))


class TakesCritical(unittest.TestCase):
    TEXT = ("Tell the watch that the relief column left the fort at dawn and will reach the river crossing "
            "in fifteen hours if the weather holds.")

    def setUp(self):
        self.t = tempfile.TemporaryDirectory()
        self.d = Path(self.t.name)
        (self.d / "voices.json").write_text(json.dumps({"schema": 1, "voices": [{"id": "dw", "refs": []}]}), encoding="utf-8")
        for k in (1, 2):
            write(self.d / ("dw_l1_t%d.wav" % k), burst_line(8))
        good = self.TEXT.lower().strip(".")
        (self.d / "asr.json").write_text(json.dumps({"dw_l1_t1": good, "dw_l1_t2": good.replace("fifteen", "fifty")}),
                                         encoding="utf-8")

    def tearDown(self):
        self.t.cleanup()

    def takes(self, *extra):
        code, out = run("takes", str(self.d), "dw", *[str(p) for p in sorted(self.d.glob("*.wav"))], "--json",
                        "--text", self.TEXT, "--asr", str(self.d / "asr.json"), "--no-sim", *extra)
        return {Path(r["file"]).name: r for r in json.loads(out)["lines"][0]["takes"]}

    def test_wrong_number_under_the_cap_is_dropped(self):
        rows = self.takes()
        self.assertLessEqual(rows["dw_l1_t2.wav"]["wer"], 0.05)
        self.assertFalse(rows["dw_l1_t1.wav"]["drop"])
        self.assertEqual(rows["dw_l1_t2.wav"]["drop"], ["critical words (script>heard): fifteen 1>0, fifty 0>1"])

    def test_no_critical_keeps_it(self):
        self.assertFalse(self.takes("--no-critical")["dw_l1_t2.wav"]["drop"])


if __name__ == "__main__":
    unittest.main()
