"""Weak answer -> remedial follow-up inserted before advancing.
Run: PYTHONPATH=src python examples/adaptive_followup.py"""
from interview_coach import InterviewCoach
from interview_coach.cli import STRONG

coach = InterviewCoach()
s = coach.start("data")
print("Q:", s["question"])
r = coach.answer(s["session_id"], "It stores data in tables.")
print("Weak score:", r["score"], "| adaptive follow-up:", r.get("adaptive_followup"))
print("Follow-up Q:", r["next_question"])
r = coach.answer(s["session_id"], STRONG["data"])
print("Follow-up score:", r["score"], "| next main Q:", r.get("next_question"))
