"""Voice Interview Coach AI — adaptive, rubric-scored interview practice."""
from .config import CoachConfig
from .service import InterviewCoach
from .models import Question, Session, State, RubricScore, AnswerRecord
from .question_bank import TRACKS, questions_for, canonical_track
from .rubric import score_answer, WEIGHTS
from .speech import SpeechPipeline, TextPipeline, OfflineTextSTT, OfflineTextTTS
from .persistence import InMemorySessionRepository, SQLiteSessionRepository
from .errors import CoachError, UnknownTrackError, SessionNotFoundError, InvalidStateError, ValidationError
__version__ = "1.0.0"
__all__ = ["CoachConfig","InterviewCoach","Question","Session","State","RubricScore","AnswerRecord",
           "TRACKS","questions_for","canonical_track","score_answer","WEIGHTS","SpeechPipeline",
           "TextPipeline","OfflineTextSTT","OfflineTextTTS","InMemorySessionRepository",
           "SQLiteSessionRepository","CoachError","UnknownTrackError","SessionNotFoundError",
           "InvalidStateError","ValidationError","__version__"]
