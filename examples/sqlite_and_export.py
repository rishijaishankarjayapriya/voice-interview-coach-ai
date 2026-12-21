"""Durable sessions + report export. Run: PYTHONPATH=src python examples/sqlite_and_export.py"""
import tempfile
from pathlib import Path
from interview_coach import InterviewCoach, CoachConfig
from interview_coach.cli import STRONG

with tempfile.TemporaryDirectory() as d:
    db = str(Path(d) / "coach.db")
    coach = InterviewCoach(config=CoachConfig(db_path=db))
    s = coach.start("backend", candidate="demo")
    while True:
        r = coach.answer(s["session_id"], STRONG["backend"])
        if r["state"] == "completed": break
    # A brand-new coach instance reads the same session back from SQLite.
    reopened = InterviewCoach(config=CoachConfig(db_path=db))
    print(reopened.export_report(s["session_id"], "markdown"))
