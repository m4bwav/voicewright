# harvestwright: minimax-audio-tools https://github.com/MiniMax-AI/audio-tools tier - 2026-12-22
"""A number written in digits (as a transcriber writes it) matches the same number said, and only that number."""
import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from test_vw import run, write, vw  # noqa: E402
from test_takes import burst_line  # noqa: E402

SAME = [
    ("2,500,000 crowns", "two million five hundred thousand crowns"),
    ("4,000,000,000 years", "four billion years"),
    ("the 3rd day", "the third day"),
    ("the 21st century", "the twenty-first century"),
    ("the 40th floor, the 12th door", "the fortieth floor, the twelfth door"),
    ("20% of them", "twenty per cent of them"),
    ("it costs $20", "it costs twenty dollars"),
    ("it costs $1", "it costs one dollar"),
    ("sold for $3.5 million", "sold for three point five million dollars"),
    ("it costs $5.50", "it costs five dollars and fifty cents"),
    ("it costs $5.50", "it costs five fifty"),
    ("it costs £5.01", "it costs five pounds and one penny"),
    ("it costs $0.50", "it costs fifty cents"),
    ("about 3.14", "about three point one four"),
    ("be there at 5.30", "be there at five thirty"),
    ("born in 1987", "born in nineteen eighty-seven"),
    ("born in 1905", "born in nineteen oh five"),
    ("opened in 2024", "opened in twenty twenty-four"),
    ("opened in 2024", "opened in two thousand and twenty-four"),
    ("105 ships", "one hundred and five ships"),
    ("100 ships", "a hundred ships"),
]
OTHER = [
    ("2,500,000 crowns", "two billion five hundred thousand crowns"),
    ("the 3rd day", "the fourth day"),
    ("the 1st gate", "the 2nd gate"),
    ("20% of them", "thirty percent of them"),
    ("it costs $5.50", "it costs five sixty"),
    ("the dose is 2.5", "the dose is twenty-five"),
    ("born in 1987", "born in nineteen seventy-seven"),
    ("born in 1905", "born in nineteen fifty"),
    ("105 ships", "one hundred and nine ships"),
]


class SpokenNumbers(unittest.TestCase):
    def test_same_number_matches_both_ways(self):
        for a, b in SAME + [(b, a) for a, b in SAME]:
            r, h = vw.pair_words(a, b)
            self.assertEqual((vw.error_rate(a, b)[0], vw.critical_words(r, h)), (0.0, []), (a, b))

    def test_another_number_is_still_critical(self):
        for a, b in OTHER + [(b, a) for a, b in OTHER]:
            self.assertTrue(vw.critical_words(*vw.pair_words(a, b)), (a, b))

    def test_ordinary_text_keeps_its_words(self):
        for s in ("the super century", "a cat and a dog", "oh five of them", "flight b52", "version 1.2.3", "$20k",
                  "nineteen eighty", "twelve twelve", "", "$", "%"):
            plain = "".join(c if c.isalnum() or c == " " else " " for c in s).split()
            digits = {"1": "one", "2": "two", "3": "three"}
            self.assertEqual(vw.norm_words(s), [digits.get(w, w) for w in plain])

    def test_range_of_say_number(self):
        self.assertEqual(vw.say_number(10 ** 6), ["one", "million"])
        self.assertEqual(vw.say_number(10 ** 15), ["1000000000000000"])
        self.assertEqual(vw.say_ordinal(112), ["one", "hundred", "twelfth"])

    def test_repeat_is_still_a_repeat(self):
        r, h = vw.pair_words("we have twelve arrows", "we have twelve twelve arrows")
        self.assertEqual(vw.word_lists(r, h)["repeated"], ["twelve"])

    def test_listed_term_with_a_dot(self):
        self.assertEqual(vw.critical_words(*vw.pair_words("at 5.30", "at five thirty"), ["5.30"], False), [])
        self.assertTrue(vw.critical_words(*vw.pair_words("at 5.30", "at five forty"), ["5.30"], False))

    def test_character_scoring_is_left_alone(self):
        self.assertEqual(vw.norm_words("気温は 20% 3.5"), ["気温は", "twenty", "three", "five"])

    def test_words_command_passes_a_right_read(self):
        with tempfile.TemporaryDirectory() as d:
            clip = Path(d) / "dw_l1_t1.wav"
            write(clip, burst_line(8))
            asr = Path(d) / "asr.json"
            for heard, want in (("On the 3rd of May 1987 the fort had 105 men.", 0), ("On the 3rd of May 1978 the fort had 105 men.", 1)):
                asr.write_text(json.dumps({"dw_l1_t1": heard}), encoding="utf-8")
                code, out = run("words", str(clip), "--text", "On the third of May nineteen eighty-seven the fort had one hundred "
                                "and five men.", "--asr", str(asr), "--json")
                self.assertEqual((code, json.loads(out)["status"]), (want, "CHECK" if want else "PASS"))


if __name__ == "__main__":
    unittest.main()
