from functools import lru_cache
import json
import os
from pathlib import Path
import time
from typing import Literal

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict

_PROJECT_ROOT = Path(__file__).resolve().parents[1]
_ENV_PATH = _PROJECT_ROOT / ".env"


class Settings(BaseSettings):
    """Configuración cargada desde variables de entorno y archivo `.env`."""

    model_config = SettingsConfigDict(
        env_file=str(_ENV_PATH),
        env_file_encoding="utf-8",
        extra="ignore",
        case_sensitive=False,
    )

    llm_provider: Literal["openai", "anthropic"] = Field(default="openai")
    openai_api_key: str | None = Field(default=None)
    anthropic_api_key: str | None = Field(default=None)
    openai_model: str = Field(default="gpt-4o-mini")
    anthropic_model: str = Field(default="claude-haiku-4-5")
    max_turns: int = Field(default=6, ge=1, le=20)
    attachment_handling_mode: Literal["local", "multimodal"] = Field(default="local")


@lru_cache
def get_settings() -> Settings:
    # region agent log
    try:
        _root = Path(__file__).resolve().parents[2]
        _payload = {
            "sessionId": "8c697b",
            "runId": "pre-fix",
            "hypothesisId": "H9_H10_H11",
            "location": "estimador-cag/app/config.py:25",
            "message": "get_settings_called",
            "data": {
                "cwd": os.getcwd(),
                "root_env_exists": (_root / ".env").is_file(),
                "estimador_env_exists": (_root / "estimador-cag" / ".env").is_file(),
                "env_openai_present": bool(os.environ.get("OPENAI_API_KEY")),
                "env_provider": os.environ.get("LLM_PROVIDER"),
            },
            "timestamp": int(time.time() * 1000),
        }
        with (_root / "debug-8c697b.log").open("a", encoding="utf-8") as _f:
            _f.write(json.dumps(_payload, ensure_ascii=True) + "\n")
    except Exception:
        pass
    # endregion
    settings = Settings()
    # region agent log
    try:
        _root = Path(__file__).resolve().parents[2]
        _payload = {
            "sessionId": "8c697b",
            "runId": "pre-fix",
            "hypothesisId": "H9_H10_H11",
            "location": "estimador-cag/app/config.py:25",
            "message": "get_settings_resolved",
            "data": {
                "resolved_provider": settings.llm_provider,
                "resolved_openai_key_present": bool(settings.openai_api_key),
                "resolved_anthropic_key_present": bool(settings.anthropic_api_key),
            },
            "timestamp": int(time.time() * 1000),
        }
        with (_root / "debug-8c697b.log").open("a", encoding="utf-8") as _f:
            _f.write(json.dumps(_payload, ensure_ascii=True) + "\n")
    except Exception:
        pass
    # endregion
    return settings
