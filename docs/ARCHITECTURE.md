# Architecture

## Layers (dependencies point inward; the core needs no network, keys, or packages)

| Layer | Module | Responsibility |
|---|---|---|
| Domain | `models.py` | `Question`, `Session`, `AnswerRecord`, `RubricScore`, state enum; dict round-trips |
| Content | `question_bank.py` | Seed data: 3 tracks × 5 questions, keywords, weak/strong follow-ups, aliases |
| Scoring | `rubric.py` | Five weighted dimensions, feedback tips, grades. Pure and deterministic |
| Speech | `speech.py` | `SpeechToText` / `TextToSpeech` protocols, offline text implementations, `SpeechPipeline` |
| Persistence | `persistence.py` | `SessionRepository` ABC; in-memory and SQLite implementations |
| Analytics/export | `analytics.py`, `export.py` | Trend, dimension/category averages; JSON + Markdown reports |
| Service | `service.py` | `InterviewCoach`: state machine, adaptive follow-ups, reporting |
| Edges | `cli.py`, `app/main.py` | Terminal UI and optional FastAPI adapter; error→exit/status mapping |

## Session state machine

```mermaid
stateDiagram-v2
  [*] --> in_progress: start(track)
  in_progress --> in_progress: answer (next question or adaptive follow-up)
  in_progress --> completed: final answer
  in_progress --> abandoned: abandon()
  completed --> [*]
  abandoned --> [*]
```
Answers to completed/abandoned sessions raise `InvalidStateError`; unknown ids
raise `SessionNotFoundError`; unknown tracks raise `UnknownTrackError`
(all subclass the built-ins old callers caught).

## Adaptive follow-ups
A weak answer (< `weak_threshold`, default 50) inserts that question's remedial
follow-up before advancing, at most `max_followups_per_question` times
(default 1), so a session always terminates. A strong answer
(≥ `strong_threshold`, default 80) returns an optional `stretch_followup`
without blocking progress. Follow-up answers are scored against the parent
question's rubric and flagged `is_followup` in analytics.

## Persistence
The service only talks to `SessionRepository`. In-memory deep-copies on
read/write (callers can't mutate stored state); SQLite stores a JSON payload
plus indexed `track`/`state` columns, so sessions survive restarts and list
filters don't parse every payload. Swap in Postgres by implementing four
methods — no service changes.

## WebSocket-ready voice design (planned, not shipped)
The seams already exist; a streaming deployment adds a transport, not a rewrite:

```mermaid
sequenceDiagram
  participant C as Browser mic
  participant W as WebSocket gateway
  participant S as STT (streaming)
  participant Coach as InterviewCoach
  participant T as TTS (streaming)
  C->>W: audio frames (Opus, 20ms)
  W->>S: forward frames
  S-->>W: partial transcripts (is_final=false)
  S-->>W: final transcript
  W->>Coach: answer(session_id, transcript)
  Coach-->>W: score + next_question / adaptive_followup
  W->>T: synthesize(next_question)
  T-->>C: audio chunks + score card event
```
Design rules: partial transcripts are display-only (scoring waits for
`is_final`); barge-in cancels TTS playback, not the session; the session id is
the resume token after a socket drop because state lives in the repository,
not the connection; per-session ordering is guaranteed by handling one final
transcript at a time. `Transcript.confidence/language/is_final` and
`SpeechOutput.audio_ref` are already shaped for this.

## Decisions
- **Transparent rubric over an LLM judge**: deterministic, free, explainable
  per point, testable offline. Trade-off: keyword coverage is gameable and
  can't judge correctness deeply — stated plainly in the README; an LLM judge
  can later implement the same `score_answer` shape behind a flag.
- **Stdlib-only core**: FastAPI is an optional edge, so tests/CLI/demo run
  anywhere Python 3.11+ does, with zero installs.
- **JSON payload in SQLite**: schema evolves with the dataclasses; indexed
  columns cover the actual query patterns (by id, track, state).
