"""
config.py — loads .env and exposes typed settings for the whole project.
"""
import os
from pathlib import Path
from dotenv import load_dotenv

# Load .env from project root (one level up from this file)
_ROOT = Path(__file__).parent
load_dotenv(_ROOT / ".env")


class Config:
    # Anthropic
    LLM_API_KEY: str = os.getenv("LLM_API_KEY", "")
    LLM_BASE_URL: str = os.getenv("LLM_BASE_URL", "https://punedhir-5708-resource.services.ai.azure.com/openai/v1")

    # Directories (resolved relative to project root)
    ROOT_DIR: Path = _ROOT
    DATA_DIR: Path = _ROOT / os.getenv("DATA_DIR", "data")
    MF_DATA_DIR: Path = _ROOT / os.getenv("MF_DATA_DIR", "data/mf_data")
    REPORTS_DIR: Path = _ROOT / os.getenv("REPORTS_DIR", "data/reports")

    # LLM
    LLM_MODEL: str = os.getenv("LLM_MODEL", "")
    LLM_MAX_TOKENS: int = int(os.getenv("LLM_MAX_TOKENS", "4096"))

    # Logging
    LOG_LEVEL: str = os.getenv("LOG_LEVEL", "INFO")

    @classmethod
    def ensure_dirs(cls) -> None:
        """Create all required directories if they don't exist."""
        for d in [cls.DATA_DIR, cls.MF_DATA_DIR, cls.REPORTS_DIR,
                  cls.MF_DATA_DIR / "flexi_cap",
                  cls.MF_DATA_DIR / "multi_asset",
                  cls.REPORTS_DIR / "mf_analyzer"]:
            d.mkdir(parents=True, exist_ok=True)


cfg = Config()
