# API

Base: `PYTHONPATH=src uvicorn app.main:app` (needs `requirements.txt`).
Interactive docs at `/docs`. The Python service (`InterviewCoach`) exposes the
same operations; HTTP is a thin adapter.

| Method | Path | Body / params | Returns |
|---|---|---|---|
| GET | `/health` | — | `{status, tracks[]}` |
| GET | `/tracks` | — | track metadata + question counts |
| POST | `/sessions` | `{track, candidate?}` | 201: session id, first question, spoken prompt |
| GET | `/sessions` | `?track=&state=` | session summaries |
| GET | `/sessions/{id}` | — | full session state |
| POST | `/sessions/{id}/answer` | `{answer}` | score, feedback, next question or adaptive/stretch follow-up, or final report |
| POST | `/sessions/{id}/abandon` | — | `{session_id, state}` |
| GET | `/sessions/{id}/report` | `?format=json\|markdown` | graded report + analytics (JSON) or Markdown text |

Tracks: `ai_engineer`, `backend`, `data` (aliases `genai`, `python`,
`data_engineer` accepted).

## Example
```bash
curl -X POST localhost:8000/sessions -H 'Content-Type: application/json' \
  -d '{"track":"ai_engineer"}'
curl -X POST localhost:8000/sessions/<id>/answer -H 'Content-Type: application/json' \
  -d '{"answer":"RAG retrieves chunk embeddings from a vector store..."}'
curl 'localhost:8000/sessions/<id>/report?format=markdown'
```

## Errors
`404` unknown session · `400` unknown track / invalid state / empty answer ·
`422` malformed body (FastAPI/Pydantic). Error body: `{"detail": "..."}`.

## Answer response (mid-session)
```json
{"session_id":"…","score":11.5,"feedback":["Cover key concepts: …"],
 "state":"in_progress","adaptive_followup":true,
 "next_question":"What is the grain of your example fact table, in one sentence?",
 "progress":"0/5"}
```
