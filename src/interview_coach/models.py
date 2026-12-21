"""Domain models: pure dataclasses, serialisable to/from plain dicts so the
same objects work in memory, in SQLite (JSON payload), and over HTTP."""
from __future__ import annotations
from dataclasses import dataclass, field, asdict
from datetime import datetime, timezone
from enum import Enum

def _now(): return datetime.now(timezone.utc).isoformat()

class State(str, Enum):
    CREATED="created"; IN_PROGRESS="in_progress"; COMPLETED="completed"; ABANDONED="abandoned"

class Difficulty(str, Enum):
    FOUNDATION="foundation"; INTERMEDIATE="intermediate"; ADVANCED="advanced"

@dataclass(frozen=True)
class Question:
    id: str; track: str; prompt: str; keywords: tuple
    category: str = "general"; difficulty: Difficulty = Difficulty.INTERMEDIATE
    followup_weak: str = ""; followup_strong: str = ""
    def to_dict(self):
        d=asdict(self); d["keywords"]=list(self.keywords); d["difficulty"]=self.difficulty.value; return d
    @classmethod
    def from_dict(cls, d):
        return cls(id=d["id"], track=d["track"], prompt=d["prompt"], keywords=tuple(d["keywords"]),
                   category=d.get("category","general"), difficulty=Difficulty(d.get("difficulty","intermediate")),
                   followup_weak=d.get("followup_weak",""), followup_strong=d.get("followup_strong",""))

@dataclass
class RubricScore:
    total: float; dimensions: dict; matched: list; missing: list
    word_count: int; feedback: list
    def to_dict(self): return asdict(self)
    @classmethod
    def from_dict(cls, d): return cls(**d)

@dataclass
class AnswerRecord:
    question_id: str; question: str; answer: str; score: RubricScore
    category: str = "general"; is_followup: bool = False; answered_at: str = field(default_factory=_now)
    def to_dict(self):
        d=asdict(self); return d
    @classmethod
    def from_dict(cls, d):
        return cls(question_id=d["question_id"], question=d["question"], answer=d["answer"],
                   score=RubricScore.from_dict(d["score"]), category=d.get("category","general"),
                   is_followup=d.get("is_followup",False), answered_at=d.get("answered_at",_now()))

@dataclass
class Session:
    id: str; track: str; state: State = State.CREATED; index: int = 0
    answers: list = field(default_factory=list)          # list[AnswerRecord]
    followups_used: dict = field(default_factory=dict)   # question_id -> count
    pending_followup: str = ""                           # prompt awaiting an answer
    candidate: str = "anonymous"
    created_at: str = field(default_factory=_now); updated_at: str = field(default_factory=_now)
    def touch(self): self.updated_at=_now()
    def to_dict(self):
        return {"id":self.id,"track":self.track,"state":self.state.value,"index":self.index,
                "answers":[a.to_dict() for a in self.answers],"followups_used":dict(self.followups_used),
                "pending_followup":self.pending_followup,"candidate":self.candidate,
                "created_at":self.created_at,"updated_at":self.updated_at}
    @classmethod
    def from_dict(cls, d):
        return cls(id=d["id"],track=d["track"],state=State(d["state"]),index=d["index"],
                   answers=[AnswerRecord.from_dict(a) for a in d.get("answers",[])],
                   followups_used=dict(d.get("followups_used",{})),
                   pending_followup=d.get("pending_followup",""),candidate=d.get("candidate","anonymous"),
                   created_at=d.get("created_at",_now()),updated_at=d.get("updated_at",_now()))
