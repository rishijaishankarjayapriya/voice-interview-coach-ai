"""Report export: JSON (machine) and Markdown (human / shareable)."""
from __future__ import annotations
import json

def report_to_json(report: dict, indent: int = 2) -> str:
    return json.dumps(report, indent=indent, default=str)

def report_to_markdown(report: dict) -> str:
    a = report.get("analytics", {})
    lines = [f"# Interview Report — {report.get('track_title', report.get('track',''))}", "",
             f"- Session: `{report['session_id']}`  State: {report['state']}",
             f"- Average: **{report['average_score']}**  Grade: **{report['grade']}**",
             f"- Answered: {a.get('answered',0)} (follow-ups: {a.get('followups_answered',0)})  "
             f"Trend/answer: {a.get('score_trend_per_answer',0)}  Weakest dimension: {a.get('weakest_dimension')}",
             "", "## Dimension averages", ""]
    for d, v in a.get("dimension_averages", {}).items():
        lines.append(f"- {d}: {v:.2f} {'#' * int(v*20)}")
    lines += ["", "## Answers", ""]
    for i, ans in enumerate(report.get("answers", []), 1):
        tag = " (follow-up)" if ans.get("is_followup") else ""
        lines += [f"### {i}. {ans['question']}{tag}", f"Score: **{ans['score']['total']}**", "",
                  f"> {ans['answer']}", ""]
        lines += [f"- {tip}" for tip in ans["score"]["feedback"]] + [""]
    lines += ["## Focus areas", ""] + [f"- {f}" for f in report.get("focus_areas", [])]
    lines += ["", "_Transparent rubric practice signal — not a hiring verdict._"]
    return "\n".join(lines) + "\n"
