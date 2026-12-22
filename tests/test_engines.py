"""Engine runners: job handling that needs no GPU or model."""
import contextlib
import importlib.util
import io
import json
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

ENG = Path(__file__).resolve().parent.parent / "skills" / "voicewright" / "scripts" / "engines"


def load(name):
    spec = importlib.util.spec_from_file_location(name, ENG / (name + ".py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


class VoxCPM2Build(unittest.TestCase):
    def setUp(self):
        self.m = load("voxcpm2")

    def test_clone_with_transcript_passes_prompt_text(self):
        text, kw = self.m.build({"mode": "clone", "text": "Hi.", "ref": "r.wav", "ref_text": " The ref line. "})
        self.assertEqual(text, "Hi.")
        self.assertEqual(kw["prompt_wav_path"], "r.wav")
        self.assertEqual(kw["prompt_text"], "The ref line.")
        self.assertNotIn("reference_wav_path", kw)

    def test_clone_without_transcript_keeps_reference_only(self):
        for job in ({"mode": "clone", "text": "Hi.", "ref": "r.wav"}, {"mode": "clone", "text": "Hi.", "ref": "r.wav", "ref_text": "  "}):
            _, kw = self.m.build(job)
            self.assertEqual(kw["reference_wav_path"], "r.wav")
            self.assertNotIn("prompt_text", kw)
            self.assertNotIn("prompt_wav_path", kw)

    def test_design_ignores_transcript(self):
        text, kw = self.m.build({"mode": "design", "text": "Hi.", "instruct": "old man", "ref_text": "x"})
        self.assertEqual(text, "(old man)Hi.")
        self.assertNotIn("prompt_text", kw)


class VoxMelJobs(unittest.TestCase):
    def setUp(self):
        self.m = load("voxmel_run")

    def test_check_needs_transcript_and_clone(self):
        self.assertEqual(self.m.check({"out": "a.wav", "text": "t", "ref": "r.wav", "ref_text": "x"}), [])
        self.assertTrue(any("ref_text" in e for e in self.m.check({"out": "a.wav", "text": "t", "ref": "r.wav"})))
        self.assertTrue(any("clones only" in e for e in self.m.check({"out": "a", "text": "t", "ref": "r", "ref_text": "x", "mode": "design"})))

    def test_paths_from_env_and_job(self):
        old = dict(os.environ)
        try:
            os.environ.pop("VOXMEL_WEIGHTS", None)
            os.environ["VOXMEL_HOME"] = "/opt/voxmel"
            home, weights = self.m.paths()
            self.assertEqual(weights, Path("/opt/voxmel") / "weights")
            home, weights = self.m.paths({"voxmel_home": "/x", "voxmel_weights": "/w"})
            self.assertEqual((home, weights), (Path("/x"), Path("/w")))
            del os.environ["VOXMEL_HOME"]
            with self.assertRaises(SystemExit):
                self.m.paths()
        finally:
            os.environ.clear()
            os.environ.update(old)

    def test_no_vendored_code(self):
        self.assertFalse((ENG / "voxcore").exists())

    def test_default_steps_eight(self):
        self.assertEqual(self.m.STEPS, 8)


class IndexTTSJobs(unittest.TestCase):
    JOB = {"out": "a.wav", "text": "t", "ref": "r.wav"}

    def setUp(self):
        self.m = load("indextts25")

    def errors(self, **k):
        return self.m.check({**self.JOB, **k})

    def test_plain_job_is_unchanged(self):
        self.assertEqual(self.errors(), [])
        self.assertEqual(self.m.options(self.JOB, None), {"lang": "EN"})

    def test_check_refuses_what_the_model_would_ignore_or_misread(self):
        for bad in ({"ref": ""}, {"duration_factor": 0}, {"duration_factor": 2.5}, {"duration_factor": float("nan")},
                    {"target_s": 0}, {"target_s": -1}, {"target_s": "4"}, {"target_s": 3, "duration_factor": 1.2},
                    {"emo_vector": {}}, {"emo_vector": [0.1] * 8}, {"emo_vector": {"sadness": 0.5}}, {"emo_vector": {"sad": 1.5}},
                    {"emo_vector": {"sad": 0.5}, "emo_ref": "e.wav"}, {"emo_alpha": 0.6}, {"emo_ref": "e.wav", "emo_alpha": 2}):
            self.assertTrue(self.errors(**bad), bad)

    def test_emotions_go_in_the_models_order_through_its_own_scaling(self):
        kw = self.m.options({**self.JOB, "emo_vector": {"calm": 0.1, "sad": 0.7}, "emo_alpha": 0.6}, lambda v: [x / 2 for x in v])
        self.assertEqual(kw["emo_vector"], [0, 0, 0.35, 0, 0, 0, 0, 0.05])
        self.assertEqual(kw["emo_alpha"], 0.6)
        self.assertEqual(self.m.options({**self.JOB, "emo_ref": "e.wav"}, None)["emo_audio_prompt"], "e.wav")

    def test_a_bad_job_stops_the_batch_before_the_model_loads(self):
        with tempfile.TemporaryDirectory() as d:
            jobs = Path(d, "jobs.json")
            jobs.write_text(json.dumps([{**self.JOB, "out": str(Path(d, "a.wav")), "emo_alpha": 0.6}]), encoding="utf-8")
            with mock.patch.object(sys, "argv", ["indextts25.py", str(jobs)]), contextlib.redirect_stderr(io.StringIO()) as err:
                self.assertEqual(self.m.main(), 2)
            self.assertIn("emo_alpha", err.getvalue())

    def length(self, target, speech=4.0, gaps=0.0):
        shots = []
        r = self.m.to_length(lambda f: shots.append(f) or speech * f + gaps, target)
        return r, shots

    def test_target_length(self):
        self.assertEqual(self.length(4.05), ((1.0, 4.0, 4.0), [1.0]))
        (factor, seconds, natural), shots = self.length(5.0)
        self.assertEqual((factor, seconds, natural, len(shots)), (1.25, 5.0, 4.0, 2))
        (_, seconds, _), shots = self.length(6.0, speech=3.0, gaps=1.0)   # silence between segments does not stretch
        self.assertAlmostEqual(seconds, 6.0)
        self.assertEqual(len(shots), 3)

    def test_out_of_range_keeps_the_natural_take(self):
        for target in (1.0, 9.0):
            self.assertEqual(self.length(target), ((1.0, 4.0, 4.0), [1.0]))
        self.assertEqual(self.length(3.0, speech=0.0)[1], [1.0])

    def test_a_worse_last_take_is_not_the_one_kept(self):
        shots, lengths = [], {1.0: 4.0, 1.25: 5.2}
        factor, seconds, _ = self.m.to_length(lambda f: shots.append(f) or lengths.get(f, 7.0), 5.0)
        self.assertEqual((factor, seconds, shots[-1]), (1.25, 5.2, 1.25))


if __name__ == "__main__":
    unittest.main()
