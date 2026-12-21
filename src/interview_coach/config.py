"""Configuration from explicit values or COACH_* environment variables."""
from __future__ import annotations
import os
from dataclasses import dataclass
from .errors import ConfigError

@dataclass(frozen=True)
class CoachConfig:
    db_path: str = ":memory:"          # ":memory:" -> in-memory repo; a path -> SQLite
    max_followups_per_question: int = 1
    weak_threshold: float = 50.0       # below: insert a remedial follow-up
    strong_threshold: float = 80.0     # at/above: offer a stretch follow-up
    min_words: int = 60                # STAR-length target used by the rubric
    log_level: str = "INFO"
    def __post_init__(self):
        if self.max_followups_per_question < 0: raise ConfigError("max_followups_per_question must be >= 0")
        if not 0 <= self.weak_threshold < self.strong_threshold <= 100:
            raise ConfigError("need 0 <= weak_threshold < strong_threshold <= 100")
        if self.min_words < 1: raise ConfigError("min_words must be >= 1")
        if self.log_level.upper() not in {"DEBUG","INFO","WARNING","ERROR","CRITICAL"}:
            raise ConfigError(f"bad log_level: {self.log_level}")
    @classmethod
    def from_env(cls, env=None) -> "CoachConfig":
        e = os.environ if env is None else env
        try:
            return cls(
                db_path=e.get("COACH_DB_PATH", ":memory:"),
                max_followups_per_question=int(e.get("COACH_MAX_FOLLOWUPS", "1")),
                weak_threshold=float(e.get("COACH_WEAK_THRESHOLD", "50")),
                strong_threshold=float(e.get("COACH_STRONG_THRESHOLD", "80")),
                min_words=int(e.get("COACH_MIN_WORDS", "60")),
                log_level=e.get("COACH_LOG_LEVEL", "INFO"),
            )
        except ValueError as exc:
            raise ConfigError(f"invalid COACH_* environment value: {exc}") from exc
