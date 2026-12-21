PYTHON ?= python3
export PYTHONPATH := src
.PHONY: test demo tracks benchmark examples api docker clean
test:      ; $(PYTHON) -m unittest discover -s tests -v
demo:      ; $(PYTHON) -m interview_coach demo --track ai_engineer
tracks:    ; $(PYTHON) -m interview_coach tracks
benchmark: ; $(PYTHON) scripts/benchmark.py
examples:  ; $(PYTHON) examples/adaptive_followup.py && $(PYTHON) examples/sqlite_and_export.py
api:       ; uvicorn app.main:app --reload
docker:    ; docker build -t voice-interview-coach-ai . && docker run --rm -p 8000:8000 voice-interview-coach-ai
clean:     ; find . -name __pycache__ -type d -prune -exec rm -rf {} +
