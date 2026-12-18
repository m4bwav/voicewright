# harvestwright: coherelabs-cohere-transcribe-2.0 https://huggingface.co/CohereLabs/cohere-transcribe-2.0 model - 2026-12-17
"""--model cohere routing and its text-only results, with fakes: no torch, no download."""
import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from test_vw import run, write, vw  # noqa: E402
from test_takes import burst_line  # noqa: E402


class CohereAsr(unittest.TestCase):
    def setUp(self):
        self.t = tempfile.TemporaryDirectory()
        self.d = Path(self.t.name)
        self.old = vw.cohere_transcriber
        self.langs = []

        def fake(lang=None):
            self.langs.append(lang)
            return lambda p: {"text": "The dwarf hammered the anvil twice."}
        vw.cohere_transcriber = fake

    def tearDown(self):
        vw.cohere_transcriber = self.old
        self.t.cleanup()

    def words(self, *extra):
        write(self.d / "a.wav", burst_line(6))
        code, out = run("words", str(self.d / "a.wav"), "--text", "The dwarf hammered the anvil twice",
                        "--transcribe", "--model", "cohere", "--json", *extra)
        return code, json.loads(out.splitlines()[-1])

    def test_routes_to_cohere_and_passes(self):
        code, r = self.words("--lang", "en")
        self.assertEqual((code, r["status"], r["wer"]), (0, "PASS", 0.0))
        self.assertEqual(self.langs, ["en"])

    def test_no_language_fields_never_wronglang(self):
        code, r = self.words("--lang", "de")
        self.assertNotEqual(r["status"], "WRONGLANG")
        self.assertNotIn("language", r)

    def test_unsupported_language_exits_2(self):
        vw.cohere_transcriber = self.old
        write(self.d / "b.wav", burst_line(6))
        code, out = run("words", str(self.d / "b.wav"), "--text", "x y z", "--transcribe", "--model", "cohere",
                        "--lang", "hi")
        self.assertEqual(code, 2)
        self.assertIn("not 'hi'", out)


if __name__ == "__main__":
    unittest.main()
