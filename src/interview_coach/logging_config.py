"""Small stdlib logging setup; library code never configures handlers itself
except through configure_logging(), called by CLI/API entrypoints."""
import logging, sys
def get_logger(name="interview_coach"): return logging.getLogger(name)
def configure_logging(level="INFO"):
    logging.basicConfig(level=getattr(logging, level.upper(), logging.INFO),
        format="%(asctime)s %(levelname)s %(name)s %(message)s", stream=sys.stderr)
