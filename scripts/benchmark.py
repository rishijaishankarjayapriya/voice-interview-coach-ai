"""Honest local benchmark: measures only this machine, this run.
No extrapolated or marketing numbers — rerun it and compare."""
import platform, statistics, sys, tempfile, time
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from interview_coach import InterviewCoach, CoachConfig, score_answer, questions_for
from interview_coach.cli import STRONG

def bench(name, fn, n):
    times = []
    for _ in range(n):
        t0 = time.perf_counter(); fn(); times.append((time.perf_counter()-t0)*1000)
    print(f"{name:<42} n={n:<5} mean={statistics.mean(times):8.3f} ms  "
          f"p50={statistics.median(times):8.3f} ms  max={max(times):8.3f} ms")

def main():
    print(f"Python {platform.python_version()} on {platform.platform()}")
    q = questions_for("ai_engineer")[0]
    bench("rubric score_answer (1 answer)", lambda: score_answer(STRONG["ai_engineer"], q.keywords), 2000)
    coach = InterviewCoach()
    bench("start session (in-memory)", lambda: coach.start("backend"), 500)
    def full():
        c = InterviewCoach(); s = c.start("data")
        while True:
            r = c.answer(s["session_id"], STRONG["data"])
            if r["state"] == "completed": return r["report"]["average_score"]
    bench("full 5-question session + report", full, 200)
    with tempfile.TemporaryDirectory() as d:
        db = str(Path(d)/"bench.db")
        def sqlite_full():
            c = InterviewCoach(config=CoachConfig(db_path=db)); s = c.start("ai_engineer")
            while True:
                r = c.answer(s["session_id"], STRONG["ai_engineer"])
                if r["state"] == "completed": return r["report"]["average_score"]
        bench("full session + report (SQLite)", sqlite_full, 50)
    print("Local wall-clock only; not a latency claim for any deployment.")

if __name__ == "__main__": main()
