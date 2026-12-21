"""InterviewCoach service: session state machine + adaptive follow-ups.

Flow: start(track) -> answer(...) * n -> completed + report.
Adaptivity: a weak answer (below weak_threshold) inserts one remedial
follow-up on the same question before advancing (bounded by
max_followups_per_question); a strong answer returns an optional stretch
follow-up without blocking progress. Every transition is persisted through
the repository, so a SQLite-backed coach survives restarts mid-interview."""
from __future__ import annotations
import uuid
from .config import CoachConfig
from .errors import InvalidStateError, ValidationError
from .logging_config import get_logger
from .models import AnswerRecord, Session, State
from .persistence import SessionRepository, repository_for
from .question_bank import TRACKS, canonical_track, questions_for
from .rubric import grade_for, score_answer
from .analytics import session_analytics
from .export import report_to_json, report_to_markdown
from .speech import SpeechPipeline

log = get_logger(__name__)

class InterviewCoach:
    def __init__(self, pipeline: SpeechPipeline | None = None,
                 repository: SessionRepository | None = None,
                 config: CoachConfig | None = None):
        self.config = config or CoachConfig()
        self.pipeline = pipeline or SpeechPipeline()
        self.repo = repository or repository_for(self.config.db_path)

    # -- introspection -----------------------------------------------------
    def tracks(self) -> list:
        return [{"id": t, **meta, "questions": len(questions_for(t))} for t, meta in TRACKS.items()]

    # -- lifecycle ---------------------------------------------------------
    def start(self, track: str = "ai_engineer", candidate: str = "anonymous") -> dict:
        track = canonical_track(track)
        s = Session(id=uuid.uuid4().hex[:12], track=track, state=State.IN_PROGRESS, candidate=candidate)
        self.repo.save(s)
        q = questions_for(track)[0]
        log.info("session started id=%s track=%s", s.id, track)
        return {"session_id": s.id, "state": s.state.value, "track": track,
                "track_title": TRACKS[track]["title"], "total_questions": len(questions_for(track)),
                "question_id": q.id, "question": q.prompt, "category": q.category,
                "difficulty": q.difficulty.value,
                "spoken_prompt": self.pipeline.synthesize(q.prompt)}

    def _load_in_progress(self, session_id: str) -> Session:
        s = self.repo.get(session_id)  # raises SessionNotFoundError
        if s.state != State.IN_PROGRESS:
            raise InvalidStateError(f"session is {s.state.value}")
        return s

    def answer(self, session_id: str, answer_text: str) -> dict:
        if not (answer_text or "").strip():
            raise ValidationError("answer must not be empty")
        s = self._load_in_progress(session_id)
        questions = questions_for(s.track)
        q = questions[s.index]
        is_followup = bool(s.pending_followup)
        prompt = s.pending_followup or q.prompt
        transcript = self.pipeline.transcribe(answer_text)
        scored = score_answer(transcript, q.keywords, min_words=self.config.min_words)
        s.answers.append(AnswerRecord(question_id=q.id, question=prompt, answer=transcript,
                                      score=scored, category=q.category, is_followup=is_followup))
        s.pending_followup = ""
        result = {"session_id": s.id, "last_score": scored.to_dict(),
                  "score": scored.total, "feedback": scored.feedback}

        # Adaptive branch: weak + follow-up budget left -> stay on this question.
        used = s.followups_used.get(q.id, 0)
        if (not is_followup and scored.total < self.config.weak_threshold
                and used < self.config.max_followups_per_question and q.followup_weak):
            s.followups_used[q.id] = used + 1
            s.pending_followup = q.followup_weak
            s.touch(); self.repo.save(s)
            log.info("adaptive follow-up id=%s q=%s score=%.1f", s.id, q.id, scored.total)
            return {**result, "state": s.state.value, "adaptive_followup": True,
                    "next_question": q.followup_weak, "question_id": q.id,
                    "spoken_prompt": self.pipeline.synthesize(q.followup_weak),
                    "progress": f"{s.index}/{len(questions)}"}

        if scored.total >= self.config.strong_threshold and q.followup_strong:
            result["stretch_followup"] = q.followup_strong  # optional, non-blocking

        s.index += 1
        if s.index >= len(questions):
            s.state = State.COMPLETED
            s.touch(); self.repo.save(s)
            log.info("session completed id=%s answers=%d", s.id, len(s.answers))
            return {**result, "state": s.state.value, "report": self.report(session_id)}
        s.touch(); self.repo.save(s)
        nxt = questions[s.index]
        return {**result, "state": s.state.value, "adaptive_followup": False,
                "next_question": nxt.prompt, "question_id": nxt.id,
                "category": nxt.category, "difficulty": nxt.difficulty.value,
                "spoken_prompt": self.pipeline.synthesize(nxt.prompt),
                "progress": f"{s.index}/{len(questions)}"}

    def abandon(self, session_id: str) -> dict:
        s = self.repo.get(session_id)
        if s.state == State.COMPLETED:
            raise InvalidStateError("completed session cannot be abandoned")
        s.state = State.ABANDONED; s.pending_followup = ""; s.touch(); self.repo.save(s)
        return {"session_id": s.id, "state": s.state.value}

    def get_session(self, session_id: str) -> dict:
        s = self.repo.get(session_id)
        return {**s.to_dict(), "total_questions": len(questions_for(s.track))}

    def list_sessions(self, track: str | None = None, state: str | None = None) -> list:
        return [{"session_id": s.id, "track": s.track, "state": s.state.value,
                 "answered": len(s.answers), "updated_at": s.updated_at}
                for s in self.repo.list(track=canonical_track(track) if track else None, state=state)]

    # -- reporting ---------------------------------------------------------
    def report(self, session_id: str) -> dict:
        s = self.repo.get(session_id)
        analytics = session_analytics(s, len(questions_for(s.track)))
        return {"session_id": s.id, "track": s.track, "track_title": TRACKS[s.track]["title"],
                "candidate": s.candidate, "state": s.state.value,
                "average_score": analytics["average_score"], "grade": analytics["grade"],
                "analytics": analytics,
                "answers": [a.to_dict() for a in s.answers],
                "focus_areas": sorted({t for a in s.answers for t in a.score.feedback
                                       if not t.startswith("Strong")})}

    def export_report(self, session_id: str, fmt: str = "json") -> str:
        report = self.report(session_id)
        if fmt == "json": return report_to_json(report)
        if fmt in ("markdown", "md"): return report_to_markdown(report)
        raise ValidationError(f"unknown export format: {fmt!r} (use json or markdown)")
