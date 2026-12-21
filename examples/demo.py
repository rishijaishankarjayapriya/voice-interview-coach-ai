"""Offline scripted demo (no keys, no network). Run: PYTHONPATH=src python examples/demo.py"""
import sys
from interview_coach.cli import main
if __name__ == "__main__":
    raise SystemExit(main(["demo", "--track", sys.argv[1] if len(sys.argv) > 1 else "ai_engineer"]))
