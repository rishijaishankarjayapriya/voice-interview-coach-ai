"""Back-compat shim: the original single-module API, re-exported from the
layered package. New code should import from the specific modules."""
from .service import InterviewCoach
from .rubric import score_answer as _score, WEIGHTS, grade_for
from .question_bank import QUESTION_BANK, TRACKS, questions_for
from .models import Session, State, Question
from .speech import SpeechPipeline, TextPipeline

def score_answer(answer, keywords):
    """Original dict-shaped scoring result."""
    r = _score(answer, keywords)
    return {"score": r.total, "keyword_coverage": r.dimensions["coverage"],
            "dimensions": r.dimensions, "matched": r.matched, "missing": r.missing,
            "word_count": r.word_count, "feedback": r.feedback}

__all__ = ["InterviewCoach","score_answer","QUESTION_BANK","TRACKS","questions_for",
           "Session","State","Question","SpeechPipeline","TextPipeline","WEIGHTS","grade_for"]
