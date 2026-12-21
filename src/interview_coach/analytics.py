"""Session analytics: pure functions over AnswerRecords."""
from __future__ import annotations
import statistics
from .rubric import WEIGHTS, grade_for

def _slope(values):
    """Least-squares slope per answer; 0.0 with fewer than two points."""
    n = len(values)
    if n < 2: return 0.0
    mx, my = (n-1)/2, sum(values)/n
    den = sum((i-mx)**2 for i in range(n))
    return round(sum((i-mx)*(v-my) for i, v in enumerate(values))/den, 2) if den else 0.0

def session_analytics(session, total_questions: int) -> dict:
    answers = session.answers
    scores = [a.score.total for a in answers]
    dims = {d: round(statistics.mean(a.score.dimensions[d] for a in answers), 3) if answers else 0.0
            for d in WEIGHTS}
    by_cat = {}
    for a in answers: by_cat.setdefault(a.category, []).append(a.score.total)
    avg = round(statistics.mean(scores), 1) if scores else 0.0
    weakest = min(dims, key=dims.get) if answers else None
    return {
        "answered": len(answers),
        "followups_answered": sum(1 for a in answers if a.is_followup),
        "completion_rate": round(min(session.index, total_questions)/total_questions, 3) if total_questions else 0.0,
        "average_score": avg, "grade": grade_for(avg),
        "median_score": round(statistics.median(scores), 1) if scores else 0.0,
        "best_score": max(scores) if scores else 0.0,
        "worst_score": min(scores) if scores else 0.0,
        "score_trend_per_answer": _slope(scores),
        "dimension_averages": dims, "weakest_dimension": weakest,
        "category_averages": {c: round(statistics.mean(v), 1) for c, v in sorted(by_cat.items())},
        "total_words": sum(a.score.word_count for a in answers),
        "avg_words_per_answer": round(statistics.mean(a.score.word_count for a in answers), 1) if answers else 0.0,
    }
