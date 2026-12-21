import json, tempfile, unittest
from pathlib import Path
from interview_coach import InterviewCoach, CoachConfig, InMemorySessionRepository, SQLiteSessionRepository
from interview_coach.cli import STRONG
from interview_coach.errors import SessionNotFoundError, ValidationError
from interview_coach.models import Session

def finish(coach, sid, track="backend"):
    while True:
        r = coach.answer(sid, STRONG[track])
        if r["state"] == "completed": return r

class TestPersistence(unittest.TestCase):
    def test_sqlite_survives_new_instance(self):
        with tempfile.TemporaryDirectory() as d:
            db = str(Path(d)/"coach.db")
            c = InterviewCoach(config=CoachConfig(db_path=db)); s = c.start("backend")
            c.answer(s["session_id"], STRONG["backend"])
            reopened = InterviewCoach(config=CoachConfig(db_path=db))
            self.assertEqual(reopened.get_session(s["session_id"])["index"], 1)
            final = finish(reopened, s["session_id"])
            self.assertEqual(final["report"]["analytics"]["answered"], 5)
    def test_sqlite_list_filter_delete(self):
        with tempfile.TemporaryDirectory() as d:
            repo = SQLiteSessionRepository(str(Path(d)/"x.db"))
            repo.save(Session(id="a", track="data")); repo.save(Session(id="b", track="backend"))
            self.assertEqual([s.id for s in repo.list(track="data")], ["a"])
            self.assertTrue(repo.delete("a")); self.assertFalse(repo.delete("a"))
            with self.assertRaises(SessionNotFoundError): repo.get("a")
            repo.close()
    def test_inmemory_isolates_copies(self):
        repo = InMemorySessionRepository(); repo.save(Session(id="a", track="data"))
        got = repo.get("a"); got.index = 99
        self.assertEqual(repo.get("a").index, 0)
    def test_session_round_trip(self):
        c = InterviewCoach(); s = c.start("data"); c.answer(s["session_id"], "vague")
        original = c.repo.get(s["session_id"])
        clone = Session.from_dict(json.loads(json.dumps(original.to_dict())))
        self.assertEqual(clone.to_dict(), original.to_dict())

class TestExportAnalytics(unittest.TestCase):
    def setUp(self):
        self.coach = InterviewCoach(); s = self.coach.start("backend")
        self.sid = s["session_id"]; finish(self.coach, self.sid)
    def test_json_export_parses(self):
        data = json.loads(self.coach.export_report(self.sid, "json"))
        self.assertEqual(data["track"], "backend"); self.assertIn("analytics", data)
    def test_markdown_export(self):
        md = self.coach.export_report(self.sid, "markdown")
        self.assertIn("# Interview Report", md); self.assertIn("Dimension averages", md)
        self.assertIn("not a hiring verdict", md)
    def test_bad_format_rejected(self):
        with self.assertRaises(ValidationError): self.coach.export_report(self.sid, "pdf")
    def test_analytics_shape(self):
        a = self.coach.report(self.sid)["analytics"]
        for k in ("average_score","median_score","score_trend_per_answer","dimension_averages",
                  "weakest_dimension","category_averages","completion_rate"):
            self.assertIn(k, a)
        self.assertEqual(a["completion_rate"], 1.0)
if __name__ == "__main__": unittest.main()
