"""CLI: `python -m interview_coach tracks|demo|interview|report`.
demo runs a scripted strong candidate offline; interview is interactive
(text today, same loop a voice client would drive)."""
from __future__ import annotations
import argparse, json, sys
from .config import CoachConfig
from .errors import CoachError
from .export import report_to_markdown
from .logging_config import configure_logging
from .service import InterviewCoach

STRONG = {
 "ai_engineer": "In my project we used retrieval over chunked documents: each chunk gets an embedding in a vector store, and at query time we retrieve the top chunks as context with citation markers, because grounding cuts hallucination; across 5000 documents latency stayed under 800 ms and we monitor citation accuracy, with a fallback when retrieval is weak. First we chunk, then embed, finally validate the answer against sources, trading off recall against cost and token budget with caching and streaming, plus observability on every metric. We keep a golden dataset for regression, track latency and cost per query, and route between agent tools using shared state in a graph with validation at each step, guardrail checks, and monitoring alerts.",
 "backend": "First, a generator uses yield for lazy iteration, so memory stays flat over 1000000 rows because items stream one by one instead of loading a list; then in FastAPI I structure router modules with pydantic validation and dependency injection, async handlers, and clear error responses. For payments I use an idempotency key with a unique constraint inside a transaction, so a retry returns the stored state instead of double-charging, and I measure with metrics and tracing: check the database index, cache hit rate, and profile before optimising. For rate limiting a token bucket per tenant in redis enforces a fair limit, however I keep a fallback if redis is down, because availability matters, and I monitor fairness across tenants with an example dashboard showing 429 rates.",
 "data": "A fact table holds measures at a declared grain with foreign keys, while a dimension table holds descriptive attributes in a star schema; for duplicates I normalise email and phone, group by key with a window function, and dedupe keeping the latest row, because re-runs must be idempotent. The pipeline is partitioned by date with checkpoint and backfill support, validation tests on freshness, schema and anomaly checks, lineage and alert routing, on a schedule. For an A/B test I pick one primary metric, estimate sample size for significance, watch guardrail metrics per segment, and make the ship decision against a pre-registered threshold, for example 2 percent lift over 14 days with 50000 users per arm, however I check segment effects before deciding.",
}

def _coach(args): return InterviewCoach(config=CoachConfig(db_path=args.db))

def cmd_tracks(args):
    for t in _coach(args).tracks():
        print(f"{t['id']:<14} {t['title']:<28} {t['questions']} questions — {t['description']}")
    return 0

def cmd_demo(args):
    coach = _coach(args)
    start = coach.start(args.track)
    print(f"Track: {start['track_title']}  Session: {start['session_id']}")
    question, sid = start["question"], start["session_id"]
    answer = STRONG[start["track"]]
    while True:
        print(f"\nQ: {question}")
        r = coach.answer(sid, answer)
        print(f"Score: {r['score']}  Feedback: {'; '.join(r['feedback'])}")
        if r.get("stretch_followup"): print(f"Stretch follow-up (optional): {r['stretch_followup']}")
        if r["state"] == "completed":
            rep = r["report"]
            print(f"\nFinal: average {rep['average_score']}  grade {rep['grade']}  "
                  f"weakest dimension {rep['analytics']['weakest_dimension']}")
            if args.export == "markdown": print("\n" + report_to_markdown(rep))
            elif args.export == "json": print(json.dumps(rep, indent=2))
            return 0
        question = r["next_question"]

def cmd_interview(args):
    coach = _coach(args); start = coach.start(args.track); sid = start["session_id"]
    question = start["question"]
    print(f"{start['track_title']} interview — {start['total_questions']} questions. Ctrl-D to stop.")
    while True:
        print(f"\nQ: {question}")
        try: text = input("Your answer: ").strip()
        except EOFError:
            print("\n" + report_to_markdown(coach.report(sid))); return 0
        if not text: continue
        r = coach.answer(sid, text)
        print(f"Score: {r['score']}  {'; '.join(r['feedback'])}")
        if r["state"] == "completed":
            print("\n" + report_to_markdown(r["report"])); return 0
        question = r["next_question"]

def cmd_report(args):
    print(_coach(args).export_report(args.session_id, args.format)); return 0

def main(argv=None):
    p = argparse.ArgumentParser(prog="interview-coach", description="Adaptive voice/text interview coach")
    p.add_argument("--db", default=":memory:", help="SQLite path for durable sessions (default in-memory)")
    p.add_argument("--log-level", default="WARNING")
    sub = p.add_subparsers(dest="command", required=True)
    sub.add_parser("tracks").set_defaults(fn=cmd_tracks)
    d = sub.add_parser("demo"); d.add_argument("--track", default="ai_engineer")
    d.add_argument("--export", choices=["none","json","markdown"], default="none"); d.set_defaults(fn=cmd_demo)
    i = sub.add_parser("interview"); i.add_argument("--track", default="ai_engineer"); i.set_defaults(fn=cmd_interview)
    r = sub.add_parser("report"); r.add_argument("session_id")
    r.add_argument("--format", choices=["json","markdown"], default="markdown"); r.set_defaults(fn=cmd_report)
    args = p.parse_args(argv); configure_logging(args.log_level)
    try: return args.fn(args)
    except CoachError as e: print(f"error: {e}", file=sys.stderr); return 2

if __name__ == "__main__": raise SystemExit(main())
