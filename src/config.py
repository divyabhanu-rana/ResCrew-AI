"""
Central configuration for the Disaster Relief Agent system.

Uses DeepSeek as the sole LLM provider.  All agents (extraction, matching,
coordination, reflection) talk to the same DeepSeek endpoint.

All tunables live here so the rest of the codebase never hardcodes them.
"""
import os

from dotenv import load_dotenv
from pydantic import BaseModel

load_dotenv()


# --- DeepSeek configuration ------------------------------------------------

class DeepSeekConfig(BaseModel):
    api_key: str = ""
    base_url: str = "https://api.deepseek.com"
    model: str = "deepseek-chat"


class Settings(BaseModel):
    deepseek: DeepSeekConfig = DeepSeekConfig()


settings = Settings(
    deepseek=DeepSeekConfig(
        api_key=os.getenv("DEEPSEEK_API_KEY", ""),
        base_url=os.getenv("DEEPSEEK_BASE_URL", "https://api.deepseek.com"),
        model=os.getenv("DEEPSEEK_MODEL", "deepseek-chat"),
    ),
)


# --- Top-level aliases (used throughout the codebase) ---------------------

DEEPSEEK_API_KEY = settings.deepseek.api_key
DEEPSEEK_BASE_URL = settings.deepseek.base_url
DEEPSEEK_MODEL = settings.deepseek.model

# Backward-compat alias so existing code referencing MODEL_NAME still works.
MODEL_NAME = DEEPSEEK_MODEL
MAX_TOKENS = 1024

# If no DeepSeek API key is present, agents fall back to deterministic
# rule-based logic.  The system remains runnable end-to-end without any
# API credentials.
LIVE_MODE = bool(DEEPSEEK_API_KEY)


# --- Orchestration / guardrail thresholds ---------------------------------

MAX_RETRIES = int(os.getenv("DISASTER_AGENT_MAX_RETRIES", "2"))
CONFIDENCE_THRESHOLD = float(
    os.getenv("DISASTER_AGENT_CONFIDENCE_THRESHOLD", "0.6")
)
MAX_INPUT_CHARS = 4000
TOP_N_MATCHES = 5
MATCH_RADIUS_KM = 50.0


# --- Storage --------------------------------------------------------------

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA_DIR = os.path.join(BASE_DIR, "data")
DB_PATH = os.getenv(
    "DISASTER_AGENT_DB_PATH", os.path.join(DATA_DIR, "disaster_relief.db")
)
RESOURCES_CSV = os.path.join(DATA_DIR, "resources.csv")
NEEDS_CSV = os.path.join(DATA_DIR, "needs.csv")
SAMPLE_CASES_CSV = os.path.join(DATA_DIR, "sample_cases.csv")
EVAL_SHEET_CSV = os.path.join(DATA_DIR, "logs_eval.csv")


# --- App ------------------------------------------------------------------

APP_ENV = os.getenv("APP_ENV", "development")
LOG_LEVEL = os.getenv("LOG_LEVEL", "INFO")
