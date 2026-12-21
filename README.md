# Voice Interview Coach AI

![Python](https://img.shields.io/badge/Python-3.11%2B-blue) ![Core](https://img.shields.io/badge/core-stdlib--only-success) ![FastAPI](https://img.shields.io/badge/FastAPI-optional-009688) ![Docker](https://img.shields.io/badge/Docker-ready-2496ED) ![Tests](https://img.shields.io/badge/tests-31%20passing-brightgreen) ![License](https://img.shields.io/badge/license-MIT-lightgrey)

**Adaptive, rubric-scored interview practice for AI Engineer, Backend, and Data roles — with a voice-ready speech pipeline, durable sessions, and honest, explainable scoring. Runs fully offline: no API keys, no installs for the core.**

![Session mockup](assets/mockup.svg)

## Why this exists
Interview practice tools give vague encouragement ("great answer!"). Candidates need the opposite: structured questions for their actual role, a score they can interrogate dimension by dimension, a follow-up that probes exactly where the answer was weak, and a report that names what to fix before the real interview. This project builds that loop as clean, layered, testable software — the same architecture a real-time voice product needs, with the speech layer behind interfaces so Whisper/TTS plug in without touching coaching logic.

## Feature matrix
| Capability | Status |
|---|---|
| Role tracks: AI Engineer, Backend, Data (5 questions each, rising difficulty) | ✅ shipped |
| Adaptive follow-ups: remedial on weak answers, stretch on strong ones | ✅ shipped |
| 5-dimension rubric (coverage, structure, specificity, clarity, depth) | ✅ shipped |
| Session state machine with typed errors and guarded transitions | ✅ shipped |
| Persistence: in-memory + SQLite behind one repository interface | ✅ shipped |
| Session analytics: trend, dimension/category averages, weakest dimension | ✅ shipped |
| Report export: JSON + Markdown | ✅ shipped |
| STT/TTS interfaces with offline text implementation | ✅ shipped |
| CLI (`tracks`, `demo`, interactive `interview`, `report`) | ✅ shipped |
| FastAPI adapter (optional dependency) + Docker + CI | ✅ shipped |
| Real Whisper STT / streaming TTS / WebSocket voice | 🗺 designed in [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md), not shipped |
| LLM-as-judge scoring | 🗺 roadmap (same interface as the rubric) |

## Quickstart (zero installs)
```bash
git clone https://github.com/rishijaishankarjayapriya/voice-interview-coach-ai
cd voice-interview-coach-ai
make demo        # scripted AI-Engineer session, offline
make tracks      # list role tracks
PYTHONPATH=src python3 -m interview_coach interview --track backend   # interactive
PYTHONPATH=src python3 -m interview_coach --db coach.db demo --track data  # durable SQLite
make test        # 31 unit tests, stdlib only
make benchmark   # honest local timings
```
Optional HTTP API: `pip install -r requirements.txt && make api`, or `make docker`.

## Demo output (real run)
```text
Track: AI Engineer  Session: d0dc7a60e575

Q: Explain how RAG works and when you would use it instead of fine-tuning.
Score: 96.0  Feedback: Strong, structured answer.
Stretch follow-up (optional): Your retrieval precision drops after a corpus update. How do you detect and debug that?
...
Final: average 93.3  grade A  weakest dimension clarity
```
And adaptivity, from `examples/adaptive_followup.py` (real run):
```text
Q: Explain the difference between a fact table and a dimension table, with an example.
Weak score: 11.5 | adaptive follow-up: True
Follow-up Q: What is the grain of your example fact table, in one sentence?
Follow-up score: 90.7 | next main Q: Write the approach for finding duplicate customers in a messy CRM table.
```
The demo candidate is scripted (`STRONG` answers in `cli.py`) — it demonstrates the loop, not a real candidate's ability.

## Architecture
```mermaid
flowchart LR
  subgraph Edges
    CLI[CLI] --- API[FastAPI adapter]
  end
  subgraph Core["Core (stdlib only)"]
    SVC[InterviewCoach service<br/>state machine + adaptivity]
    QB[Question bank<br/>3 tracks × 5]
    RUB[Rubric scorer<br/>5 dimensions]
    AN[Analytics + export<br/>JSON / Markdown]
    SP[SpeechPipeline<br/>STT / TTS protocols]
  end
  subgraph Persistence
    MEM[In-memory repo]
    SQL[SQLite repo]
  end
  CLI --> SVC; API --> SVC
  SVC --> QB; SVC --> RUB; SVC --> AN; SVC --> SP
  SVC --> MEM; SVC --> SQL
  SP -.->|planned| VOICE[Whisper STT + streaming TTS<br/>over WebSocket]
```

```mermaid
sequenceDiagram
  participant U as Candidate
  participant C as InterviewCoach
  participant R as Rubric
  participant DB as Repository
  U->>C: start("ai_engineer")
  C->>DB: save session (in_progress)
  C-->>U: Q1 + spoken prompt (TTS seam)
  U->>C: answer(transcript via STT seam)
  C->>R: score vs question keywords
  alt weak (<50) and follow-up budget left
    C-->>U: remedial follow-up, same question
  else strong (>=80)
    C-->>U: next question + optional stretch follow-up
  else
    C-->>U: next question
  end
  U->>C: final answer
  C-->>U: graded report + analytics (JSON/Markdown)
```

## Rubric (published weights, deterministic)
| Dimension | Weight | Signal |
|---|---|---|
| Coverage | 0.40 | share of the question's key concepts mentioned |
| Structure | 0.20 | length toward STAR target + sequencing markers |
| Specificity | 0.15 | concrete numbers / named examples |
| Clarity | 0.10 | sentence length, filler words |
| Depth | 0.15 | tradeoffs, risks, measurement, fallbacks |

Same answer in → same score out, every point explainable. It is a practice signal, **not a hiring verdict**, and keyword coverage can be gamed by stuffing terms — see Decisions.

## API
Full reference in [docs/API.md](docs/API.md). Summary:

| Method | Path | Purpose |
|---|---|---|
| GET | `/health`, `/tracks` | liveness, track catalogue |
| POST | `/sessions` | start a session (`{track, candidate?}`) |
| GET | `/sessions`, `/sessions/{id}` | list / inspect sessions |
| POST | `/sessions/{id}/answer` | score an answer, get next question/follow-up/report |
| POST | `/sessions/{id}/abandon` | end a session early |
| GET | `/sessions/{id}/report?format=json\|markdown` | graded report + analytics |

## Benchmark (honest, local)
`scripts/benchmark.py`, Python 3.12.3 on the author's Linux dev machine, one run — rerun it on yours:
```text
rubric score_answer (1 answer)             n=2000  mean=   0.068 ms  p50=   0.064 ms
start session (in-memory)                  n=500   mean=   0.029 ms  p50=   0.025 ms
full 5-question session + report           n=200   mean=   1.801 ms  p50=   1.750 ms
full session + report (SQLite)             n=50    mean=   3.609 ms  p50=   3.582 ms
```
These are local wall-clock timings of pure-Python logic, not deployment latency claims. With real STT/TTS, speech I/O would dominate by orders of magnitude.

## Configuration
`CoachConfig` (or `COACH_*` env vars): `COACH_DB_PATH` (`:memory:` or a SQLite path), `COACH_MAX_FOLLOWUPS`, `COACH_WEAK_THRESHOLD`, `COACH_STRONG_THRESHOLD`, `COACH_MIN_WORDS`, `COACH_LOG_LEVEL`. Invalid values fail fast with `ConfigError`.

## Project structure
```text
src/interview_coach/  models · question_bank · rubric · speech · persistence
                      analytics · export · service · config · errors · cli
app/main.py           optional FastAPI adapter
examples/             demo · adaptive follow-up · SQLite + export
scripts/benchmark.py  honest local benchmark
tests/                31 stdlib unit tests (rubric, service, persistence, export, speech, config, CLI)
docs/                 ARCHITECTURE.md (incl. WebSocket voice design) · API.md
assets/mockup.svg     UI mockup (labelled as such)
```

## Decisions
- **Transparent rubric before LLM judge** — deterministic, free, explainable, offline-testable. Known limit: it rewards mentioning concepts, not being right about them. An LLM judge can later sit behind the same scoring shape.
- **Stdlib-only core, FastAPI at the edge** — anyone can run tests/demo/CLI with zero installs; the API is one adapter, not the product.
- **Repository interface with two implementations** — in-memory for tests, SQLite for durability; Postgres later is four methods, no service change.
- **Bounded adaptivity** — at most one remedial follow-up per question by default, so sessions always terminate and scores stay comparable.

## Security & privacy
No secrets, no network calls, no telemetry in the core. Answers are stored only where you point `COACH_DB_PATH`; the API has no auth (add it before exposing beyond localhost), validates answer length, and returns typed errors without stack traces. Treat stored transcripts as personal data in a real deployment.

## Roadmap
- Whisper/Deepgram STT + streaming TTS over WebSocket (design in docs/ARCHITECTURE.md)
- LLM-as-judge scoring behind the rubric interface, with rubric fallback
- Company/role question packs, spaced-repetition review of weak dimensions
- Auth + per-user history, progress over time

## Testing
```bash
make test   # 31 tests, offline, ~0.05s
```

Built by [Rishi Jaishankar Jayapriya](https://github.com/rishijaishankarjayapriya) — AI/ML Engineer (GenAI, LangChain/LangGraph, RAG, FastAPI). Original portfolio project, built independently. MIT licensed.
