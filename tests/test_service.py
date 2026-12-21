import unittest
from interview_coach import InterviewCoach, CoachConfig
from interview_coach.cli import STRONG
from interview_coach.errors import (InvalidStateError, SessionNotFoundError,
                                   UnknownTrackError, ValidationError)

def finish(coach, sid, track):
    while True:
        r = coach.answer(sid, STRONG[track])
        if r["state"] == "completed": return r

class TestService(unittest.TestCase):
    def test_all_tracks_complete_with_strong_answers(self):
        for track in ("ai_engineer","backend","data"):
            c = InterviewCoach(); s = c.start(track)
            self.assertEqual(s["total_questions"], 5)
            final = finish(c, s["session_id"], track)
            self.assertIn(final["report"]["grade"], "AB")
            self.assertEqual(final["report"]["analytics"]["answered"], 5)
    def test_track_aliases(self):
        c = InterviewCoach()
        self.assertEqual(c.start("genai")["track"], "ai_engineer")
        self.assertEqual(c.start("python")["track"], "backend")
    def test_unknown_track_and_session(self):
        c = InterviewCoach()
        with self.assertRaises(UnknownTrackError): c.start("cooking")
        with self.assertRaises(SessionNotFoundError): c.answer("nope", "x")
        with self.assertRaises(ValueError): c.start("cooking")  # back-compat
    def test_weak_answer_inserts_adaptive_followup_once(self):
        c = InterviewCoach(); s = c.start("data")
        r = c.answer(s["session_id"], "Tables store data.")
        self.assertTrue(r["adaptive_followup"]); self.assertEqual(r["progress"], "0/5")
        r2 = c.answer(s["session_id"], "Still vague.")
        self.assertFalse(r2.get("adaptive_followup"))  # budget spent, advances
        self.assertEqual(r2["progress"], "1/5")
    def test_followups_can_be_disabled(self):
        c = InterviewCoach(config=CoachConfig(max_followups_per_question=0))
        s = c.start("data"); r = c.answer(s["session_id"], "Tables.")
        self.assertFalse(r["adaptive_followup"])
    def test_strong_answer_offers_stretch(self):
        c = InterviewCoach(); s = c.start("ai_engineer")
        r = c.answer(s["session_id"], STRONG["ai_engineer"])
        self.assertIn("stretch_followup", r)
    def test_completed_and_abandoned_reject_answers(self):
        c = InterviewCoach(); s = c.start("backend"); finish(c, s["session_id"], "backend")
        with self.assertRaises(InvalidStateError): c.answer(s["session_id"], STRONG["backend"])
        s2 = c.start("backend"); c.abandon(s2["session_id"])
        with self.assertRaises(InvalidStateError): c.answer(s2["session_id"], "x")
    def test_empty_answer_rejected(self):
        c = InterviewCoach(); s = c.start("data")
        with self.assertRaises(ValidationError): c.answer(s["session_id"], "   ")
    def test_list_and_get_session(self):
        c = InterviewCoach(); s = c.start("data"); c.start("backend")
        self.assertEqual(len(c.list_sessions()), 2)
        self.assertEqual(len(c.list_sessions(track="data")), 1)
        self.assertEqual(c.get_session(s["session_id"])["state"], "in_progress")
if __name__ == "__main__": unittest.main()
