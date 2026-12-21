"""Seed question bank: three role tracks, five questions each, difficulty
rising within a track. Every question carries rubric keywords plus a remedial
(weak-answer) and a stretch (strong-answer) adaptive follow-up."""
from __future__ import annotations
from .models import Question, Difficulty as D
from .errors import UnknownTrackError

def _q(id,track,prompt,kw,cat,diff,weak,strong):
    return Question(id,track,prompt,tuple(kw),cat,diff,weak,strong)

TRACKS = {
 "ai_engineer": {"title":"AI Engineer","description":"LLM apps, RAG, agents, evaluation, production GenAI."},
 "backend": {"title":"Backend Engineer","description":"APIs, data modelling, concurrency, reliability, system design."},
 "data": {"title":"Data Engineer / Analyst","description":"SQL, pipelines, modelling, quality, experimentation."},
}
ALIASES = {"genai":"ai_engineer","ai":"ai_engineer","python":"backend","data_engineer":"data","analytics":"data"}

QUESTIONS = [
 # --- AI Engineer ---
 _q("ai1","ai_engineer","Explain how RAG works and when you would use it instead of fine-tuning.",
    ["retrieval","embedding","chunk","vector","context","citation"],"rag",D.FOUNDATION,
    "Walk me through one query end to end: what happens between the user question and the cited answer?",
    "Your retrieval precision drops after a corpus update. How do you detect and debug that?"),
 _q("ai2","ai_engineer","How do you evaluate an LLM application before and after release?",
    ["golden","dataset","metric","regression","latency","cost"],"evaluation",D.INTERMEDIATE,
    "Name one metric you would gate a release on, and what threshold would block it.",
    "How do you evaluate faithfulness when there is no single correct answer?"),
 _q("ai3","ai_engineer","Design a multi-agent workflow for a complex, multi-step task.",
    ["agent","state","graph","tool","routing","validation"],"agents",D.INTERMEDIATE,
    "Where does shared state live, and what happens when one agent fails mid-run?",
    "How do you bound cost and loops when agents can call each other?"),
 _q("ai4","ai_engineer","How do you control hallucinations and unsafe output in production?",
    ["grounding","guardrail","validation","fallback","monitoring","citation"],"reliability",D.ADVANCED,
    "Give one concrete guardrail you would ship on day one and how you would test it.",
    "How do you trade off refusal rate against usefulness, and who decides?"),
 _q("ai5","ai_engineer","Design an LLM feature for 100k daily users: latency, cost, caching, observability.",
    ["latency","cache","streaming","token","observability","fallback"],"system_design",D.ADVANCED,
    "Which single bottleneck do you attack first, and how do you measure it?",
    "Traffic spikes 10x for an hour. What degrades gracefully, and what must not?"),
 # --- Backend ---
 _q("be1","backend","Explain Python generators and when you would use them over lists.",
    ["yield","lazy","memory","iterator"],"python",D.FOUNDATION,
    "Show a case where a generator saves real memory, with rough numbers.",
    "How do generators interact with async iteration and backpressure?"),
 _q("be2","backend","How do you structure a FastAPI service for a growing team?",
    ["router","pydantic","dependency","validation","async"],"api_design",D.FOUNDATION,
    "Where does validation live, and what do you return on a bad request?",
    "How do you version the API without breaking existing clients?"),
 _q("be3","backend","Design idempotent payment processing: retries must never double-charge.",
    ["idempotency","key","transaction","unique","retry","state"],"reliability",D.INTERMEDIATE,
    "A retry arrives while the first attempt is still running. What exactly happens?",
    "How do you reconcile with the payment provider when your DB and theirs disagree?"),
 _q("be4","backend","Your API p95 latency doubled overnight. How do you debug it?",
    ["metric","trace","database","index","cache","profile"],"debugging",D.INTERMEDIATE,
    "What is the first dashboard or query you open, and what are you looking for?",
    "The cause is a slow query on a table you cannot lock. What is your fix path?"),
 _q("be5","backend","Design a rate limiter for a public API used by many tenants.",
    ["token","bucket","redis","tenant","limit","fairness"],"system_design",D.ADVANCED,
    "Where does the counter live, and what happens when that store is down?",
    "How do you keep one noisy tenant from starving everyone else?"),
 # --- Data ---
 _q("da1","data","Explain the difference between a fact table and a dimension table, with an example.",
    ["fact","dimension","grain","key","measure","star"],"modelling",D.FOUNDATION,
    "What is the grain of your example fact table, in one sentence?",
    "When would you denormalise, and what does it cost you later?"),
 _q("da2","data","Write the approach for finding duplicate customers in a messy CRM table.",
    ["group","duplicate","normalise","key","window","dedupe"],"sql",D.FOUNDATION,
    "Which fields decide two rows are the same customer, and what if they conflict?",
    "How do you make the dedupe safe to re-run every night?"),
 _q("da3","data","Design a daily ETL pipeline that is safe to re-run after a failure.",
    ["idempotent","partition","checkpoint","backfill","validation","schedule"],"pipelines",D.INTERMEDIATE,
    "The job dies halfway through a day. What state is the warehouse in?",
    "Source data arrives six hours late, twice a week. How does the design absorb that?"),
 _q("da4","data","How do you guarantee data quality for a dashboard executives trust?",
    ["test","freshness","schema","anomaly","lineage","alert"],"quality",D.INTERMEDIATE,
    "Name three checks you would run before publishing, and their failure action.",
    "A metric moves 30% overnight. How do you tell a real change from a pipeline bug?"),
 _q("da5","data","Design an A/B test readout: metric, guardrails, and when you would ship.",
    ["metric","significance","sample","guardrail","segment","decision"],"experimentation",D.ADVANCED,
    "What sample size or runtime do you need, and how did you estimate it?",
    "The primary metric is flat but a segment is strongly positive. Ship or not?"),
]

def canonical_track(track: str) -> str:
    t = (track or "").strip().lower().replace(" ", "_").replace("-", "_")
    t = ALIASES.get(t, t)
    if t not in TRACKS: raise UnknownTrackError(f"unknown track: {track!r} (have: {', '.join(TRACKS)})")
    return t

def questions_for(track: str) -> list:
    t = canonical_track(track)
    return [q for q in QUESTIONS if q.track == t]

# Back-compat shape used by the original demo/API.
QUESTION_BANK = {t: [{"id":q.id,"question":q.prompt,"keywords":list(q.keywords)} for q in questions_for(t)]
                 for t in TRACKS}
