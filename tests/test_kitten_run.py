# harvestwright: al-kittentts https://github.com/KittenML/KittenTTS tier A 2026-12-03
import importlib.util
import json
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
spec = importlib.util.spec_from_file_location("kitten_run", ROOT / "skills/voicewright/scripts/engines/kitten_run.py")
kr = importlib.util.module_from_spec(spec)
spec.loader.exec_module(kr)


class KittenRun(unittest.TestCase):
    def test_models(self):
        self.assertEqual(kr.MODELS["pico"], ("KittenML/kitten-tts-2-pico", "int4"))
        self.assertIsNone(kr.MODELS["nano"][1])

    def test_all_done_skips_model_load(self):
        with tempfile.TemporaryDirectory() as d:
            wav = Path(d, "a.wav")
            wav.write_bytes(b"x")
            jobs = Path(d, "jobs.json")
            jobs.write_text(json.dumps([{"out": str(wav), "text": "hi"}]), encoding="utf-8")
            self.assertEqual(kr.pending(json.loads(jobs.read_text())), [])
            self.assertEqual(kr.main([str(jobs)]), 0)

    def test_empty_text_stops_before_the_engine_loads(self):
        with tempfile.TemporaryDirectory() as d:
            jobs = Path(d, "jobs.json")
            for text in ("", "  \n", None):
                jobs.write_text(json.dumps([{"out": d + "/a.wav", "text": "hi"}, {"out": d + "/b.wav", "text": text}]), encoding="utf-8")
                with self.assertRaisesRegex(SystemExit, r"job 2 \(.*b\.wav\): no text$"):
                    kr.main([str(jobs)])
            jobs.write_text(json.dumps([{"text": "hi"}]), encoding="utf-8")
            with self.assertRaisesRegex(SystemExit, r"job 1 \(\?\): no out"):
                kr.main([str(jobs)])
            self.assertEqual([p.name for p in Path(d).iterdir()], ["jobs.json"])


if __name__ == "__main__":
    unittest.main()
