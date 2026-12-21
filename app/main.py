"""FastAPI adapter (optional dependency). Core logic lives in
interview_coach.service; this layer only maps HTTP <-> service calls and
typed errors <-> status codes. Run: PYTHONPATH=src uvicorn app.main:app"""
import os
from fastapi import FastAPI, HTTPException, Query
from fastapi.responses import PlainTextResponse
from pydantic import BaseModel, Field
from interview_coach import CoachConfig, InterviewCoach
from interview_coach.errors import InvalidStateError, SessionNotFoundError, UnknownTrackError, ValidationError

app = FastAPI(title="Voice Interview Coach AI", version="1.0.0",
              description="Adaptive rubric-scored interview practice. See docs/API.md.")
coach = InterviewCoach(config=CoachConfig.from_env())

class Start(BaseModel):
    track: str = "ai_engineer"
    candidate: str = "anonymous"
class Answer(BaseModel):
    answer: str = Field(min_length=1, max_length=20000)

def _guard(fn):
    try: return fn()
    except SessionNotFoundError: raise HTTPException(404, "session not found")
    except (UnknownTrackError, InvalidStateError, ValidationError) as e: raise HTTPException(400, str(e))

@app.get("/health")
def health(): return {"status": "ok", "tracks": [t["id"] for t in coach.tracks()]}

@app.get("/tracks")
def tracks(): return coach.tracks()

@app.post("/sessions", status_code=201)
def start(body: Start): return _guard(lambda: coach.start(body.track, body.candidate))

@app.get("/sessions")
def list_sessions(track: str | None = None, state: str | None = None):
    return _guard(lambda: coach.list_sessions(track, state))

@app.get("/sessions/{session_id}")
def get_session(session_id: str): return _guard(lambda: coach.get_session(session_id))

@app.post("/sessions/{session_id}/answer")
def answer(session_id: str, body: Answer):
    return _guard(lambda: coach.answer(session_id, body.answer))

@app.post("/sessions/{session_id}/abandon")
def abandon(session_id: str): return _guard(lambda: coach.abandon(session_id))

@app.get("/sessions/{session_id}/report")
def report(session_id: str, format: str = Query("json", pattern="^(json|markdown)$")):
    if format == "markdown":
        return PlainTextResponse(_guard(lambda: coach.export_report(session_id, "markdown")),
                                 media_type="text/markdown")
    return _guard(lambda: coach.report(session_id))
