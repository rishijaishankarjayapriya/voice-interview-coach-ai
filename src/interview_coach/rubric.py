"""Transparent rubric scoring. Five dimensions, fixed published weights, no
model calls: the same answer always earns the same score, and every point is
explainable to the candidate. This is a practice signal, not a hiring verdict."""
from __future__ import annotations
import re
from .models import RubricScore

WEIGHTS = {"coverage":0.40,"structure":0.20,"specificity":0.15,"clarity":0.10,"depth":0.15}
_STAR = ("situation","task","action","result","first","then","finally","because")
_DEPTH = ("tradeoff","trade-off","because","however","instead","risk","measure","monitor","fallback","edge case")
_FILLER = ("um","uh","like","basically","actually","stuff","things")

def score_answer(answer: str, keywords, min_words: int = 60) -> RubricScore:
    text = (answer or "").strip(); low = text.lower()
    words = text.split(); n = len(words)
    hits = [k for k in keywords if k.lower() in low]
    missing = [k for k in keywords if k not in hits]
    coverage = len(hits)/len(keywords) if keywords else 0.0
    star = sum(1 for m in _STAR if m in low)
    structure = min(1.0, 0.6*min(1.0, n/max(min_words,1)) + 0.4*min(1.0, star/3))
    specificity = 1.0 if re.search(r"\d", text) else (0.6 if "example" in low or "project" in low else 0.3)
    sentences = [s for s in re.split(r"[.!?]+", text) if s.strip()]
    avg_len = n/max(len(sentences),1)
    filler = sum(low.split().count(f) for f in _FILLER)
    clarity = max(0.0, min(1.0, (1.0 if 8 <= avg_len <= 28 else 0.6) - 0.05*filler)) if n else 0.0
    depth = min(1.0, sum(1 for m in _DEPTH if m in low)/3)
    dims = {"coverage":round(coverage,3),"structure":round(structure,3),
            "specificity":round(specificity,3),"clarity":round(clarity,3),"depth":round(depth,3)}
    total = round(100*sum(WEIGHTS[k]*dims[k] for k in WEIGHTS), 1)
    tips = []
    if coverage < 0.6: tips.append(f"Cover key concepts: {', '.join(missing)}")
    if n < min_words: tips.append(f"Use STAR structure (situation, task, action, result); aim for {min_words}+ words, you gave {n}.")
    if specificity < 1: tips.append("Add a concrete number or named example to prove impact.")
    if depth < 0.5: tips.append("Show depth: name a tradeoff, a risk, or how you would measure success.")
    if clarity < 0.6 and n: tips.append("Tighten delivery: shorter sentences, fewer filler words.")
    return RubricScore(total=total, dimensions=dims, matched=hits, missing=missing,
                       word_count=n, feedback=tips or ["Strong, structured answer."])

def grade_for(avg: float) -> str:
    return "A" if avg>=80 else "B" if avg>=65 else "C" if avg>=50 else "D"
