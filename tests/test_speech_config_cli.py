import io, unittest
from contextlib import redirect_stdout
from interview_coach import CoachConfig, SpeechPipeline, TextPipeline
from interview_coach.cli import main
from interview_coach.errors import ConfigError
from interview_coach.speech import OfflineTextSTT, OfflineTextTTS, SpeechToText, TextToSpeech

class TestSpeech(unittest.TestCase):
    def test_offline_pipeline_round_trip(self):
        p = TextPipeline()
        self.assertEqual(p.transcribe("  hello  "), "hello")
        self.assertEqual(p.synthesize("Question?"), "[spoken] Question?")
        self.assertTrue(p.transcribe_detailed("hi").is_final)
    def test_interfaces_satisfied(self):
        self.assertIsInstance(OfflineTextSTT(), SpeechToText)
        self.assertIsInstance(OfflineTextTTS(), TextToSpeech)
        custom = SpeechPipeline(stt=OfflineTextSTT(), tts=OfflineTextTTS())
        self.assertEqual(custom.transcribe("x"), "x")

class TestConfig(unittest.TestCase):
    def test_from_env(self):
        cfg = CoachConfig.from_env({"COACH_DB_PATH":"/tmp/x.db","COACH_MIN_WORDS":"40"})
        self.assertEqual((cfg.db_path, cfg.min_words), ("/tmp/x.db", 40))
    def test_invalid_config_rejected(self):
        with self.assertRaises(ConfigError): CoachConfig(weak_threshold=90, strong_threshold=80)
        with self.assertRaises(ConfigError): CoachConfig.from_env({"COACH_MIN_WORDS":"abc"})

class TestCli(unittest.TestCase):
    def run_cli(self, argv):
        buf = io.StringIO()
        with redirect_stdout(buf): code = main(argv)
        return code, buf.getvalue()
    def test_tracks(self):
        code, out = self.run_cli(["tracks"])
        self.assertEqual(code, 0); self.assertIn("ai_engineer", out); self.assertIn("data", out)
    def test_demo_completes(self):
        code, out = self.run_cli(["demo","--track","backend"])
        self.assertEqual(code, 0); self.assertIn("Final: average", out)
    def test_demo_bad_track_exit_code(self):
        code, _ = self.run_cli(["demo","--track","cooking"])
        self.assertEqual(code, 2)
if __name__ == "__main__": unittest.main()
