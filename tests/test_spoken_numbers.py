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
    ("212,345 stars", "two hundred twelve thousand three hundred and forty-five stars"),
    ("her 105th birthday", "her one hundred and fifth birthday"),
    ("on May 20 1987", "on May twenty nineteen eighty-seven"),
    ("in 2008 and 1908", "in two thousand and eight and nineteen oh eight"),
    ("at 6.45 sharp", "at 6:45 sharp"),
    ("agent 007", "agent zero zero seven"),
    ("at 8.05 tonight", "at eight oh five tonight"),
    ("at 8.05 tonight", "at 8:05 tonight"),
    ("a pie is 9.99", "a pie is nine ninety-nine"),
    ("patch 2.4.1 is out", "patch two point four point one is out"),
    ("patch 2.4.1 is out", "patch two four one is out"),
    ("only 97.35% came", "only ninety-seven point three five percent came"),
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
    # the same digits or words in another order
    ("it took 5.19 seconds", "it took 5.91 seconds"),
    ("it took 5.19 seconds", "it took five point nine one seconds"),
    ("it took 20.16 seconds", "it took 21.06 seconds"),
    ("2,500,300 crowns", "2,300,500 crowns"),
    ("304 of us", "four hundred and three of us"),
    ("it costs $3.09", "it costs $9.03"),
    ("12 archers and 9 riders", "9 archers and 12 riders"),
    ("5.5 wide and 5 tall", "5 wide and 5.5 tall"),
    ("the 2nd boat in the 5th berth", "the 5th boat in the 2nd berth"),
    # a year inside a bigger number, and an amount read digit by digit
    ("lot 51,987", "lot fifty nineteen eighty-seven"),
    ("lot 21,920", "lot twenty nineteen twenty"),
    ("lot 62,020", "lot sixty twenty twenty"),
    ("340 crates", "three four zero crates"),
]
# the point lost or moved: a decimal without it is another number, unless it can be a time or a price
POINT = [
    ("the dose is 3.14", "the dose is three one four"),
    ("the dose is 12.75", "the dose is twelve seven five"),
    ("the dose is 0.375", "the dose is zero three seven five"),
    ("the dose is 2.5", "the dose is two five"),
    ("the dose is 3.05", "the dose is three five"),
    ("the dose is 6.122", "the dose is point six one two two"),
    ("the dose is 6.122", "the dose is six one point two two"),
    ("only 99.95% came", "only ninety-nine nine five percent came"),
    ("only 99.95% came", "only ninety-nine ninety-five percent came"),
    ("it cost $1.25 million", "it cost one two five million dollars"),
    ("it cost 1.25 million", "it cost one twenty-five million"),
    ("the dose is two point five", "the dose is two five"),
]
# a word is lost, no number changes: an error, not a critical one
LOST = [
    ("between 100 and 200 men", "between 100, 200 men"),
    ("three hundred and four hundred", "three hundred, four hundred"),
    ("five dollars and two horses", "five dollars, two horses"),
    ("a thousand and one of them died", "a thousand, one of them died"),
]


class SpokenNumbers(unittest.TestCase):
    def test_same_number_matches_both_ways(self):
        for a, b in SAME + [(b, a) for a, b in SAME]:
            r, h = vw.pair_words(a, b)
            self.assertEqual((vw.error_rate(a, b)[0], vw.critical_words(r, h)), (0.0, []), (a, b))

    def test_another_number_is_still_critical(self):
        for a, b in OTHER + POINT + [(b, a) for a, b in OTHER + POINT]:
            self.assertTrue(vw.critical_words(*vw.pair_words(a, b)), (a, b))

    def test_a_lost_and_is_still_an_error(self):
        for a, b in LOST:
            self.assertEqual(vw.error_rate(a, b)[1:], (0, 1, 0), (a, b))
            self.assertEqual(vw.critical_words(*vw.pair_words(a, b)), [], (a, b))

    def test_order_allows_words_that_sound_like_numbers(self):
        for a, b in (("two men go to four forts", "to men go to for forts"), ("go forth", "go fourth"),
                     ("the score is five point four", "the score is five point for"), ("he won point five", "he one point five"),
                     ("we have to go to the two towers", "we have to go to the to towers")):
            self.assertEqual(vw.critical_words(*vw.pair_words(a, b)), [], (a, b))

    def test_order_is_named(self):
        self.assertEqual(vw.critical_text(vw.critical_words(*vw.pair_words("12 archers, 9 riders", "9 archers, 12 riders"))),
                         "order of twelve, nine 1>0")
        self.assertEqual(vw.critical_text(vw.critical_words(*vw.pair_words("it took 5.19", "it took 5.91"))),
                         "five point one nine 1>0, five point nine one 0>1")

    def test_ordinary_text_keeps_its_words(self):
        for s in ("the super century", "a cat and a dog", "oh five of them", "flight b52", "version 1.2.3", "$20k",
                  "nineteen eighty", "twelve twelve", "", "$", "%"):
            plain = "".join(c if c.isalnum() or c == " " else " " for c in s).split()
            digits = {"1": "one", "2": "two", "3": "three"}
            self.assertEqual(vw.norm_words(s), [digits.get(w, w) for w in plain])

    def test_range_of_say_number(self):
        self.assertEqual(vw.say_number(10 ** 6), ["one", "million"])
        self.assertEqual(vw.say_number(10 ** 15), ["1000000000000000"])
        self.assertEqual(vw.norm_words("112th"), ["one", "hundred", "twelfth"])
        self.assertEqual(vw.norm_words("9" * 20), ["9" * 20])

    def test_repeat_is_still_a_repeat(self):
        r, h = vw.pair_words("we have twelve arrows", "we have twelve twelve arrows")
        self.assertEqual(vw.word_lists(r, h)["repeated"], ["twelve"])

    def test_listed_term_with_a_dot(self):
        self.assertEqual(vw.critical_words(*vw.pair_words("at 5.30", "at five thirty"), ["5.30"], False), [])
        self.assertTrue(vw.critical_words(*vw.pair_words("at 5.30", "at five forty"), ["5.30"], False))
        self.assertTrue(vw.critical_words(*vw.pair_words("105 dogs ran", "one hundred and six dogs ran"), ["105 dogs"], False))
        self.assertEqual(vw.critical_words(*vw.pair_words("105 dogs ran", "one hundred and five dogs ran"), ["105 dogs"], False), [])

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
