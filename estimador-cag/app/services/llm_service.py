from __future__ import annotations
import json
import site
from pathlib import Path
import time

from app.config import Settings, get_settings
def generate_estimation(
    *,
    system_prompt: str,
    user_prompt: str,
    settings: Settings | None = None,
) -> str:
    """Genera una estimación con mensajes system/user ya renderizados."""
    # region agent log
    try:
        import json
        import time
        from pathlib import Path

        _payload = {
            "sessionId": "8c697b",
            "runId": "post-fix",
            "hypothesisId": "H5",
            "location": "estimador-cag/app/services/llm_service.py:10",
            "message": "generate_estimation_called",
            "data": {"provider_configured": settings.llm_provider if settings else None},
            "timestamp": int(time.time() * 1000),
        }
        _log_path = Path(__file__).resolve().parents[3] / "debug-8c697b.log"
        with _log_path.open("a", encoding="utf-8") as _f:
            _f.write(json.dumps(_payload, ensure_ascii=True) + "\n")
    except Exception:
        pass
    # endregion

    cfg = settings or get_settings()
    package_fallback_dir = Path(__file__).resolve().parents[2] / ".venv" / "Lib" / "site-packages"

    if cfg.llm_provider == "openai":
        # region agent log
        try:
            _payload = {
                "sessionId": "8c697b",
                "runId": "pre-fix",
                "hypothesisId": "H12",
                "location": "estimador-cag/app/services/llm_service.py:32",
                "message": "openai_branch_config_check",
                "data": {
                    "provider": cfg.llm_provider,
                    "openai_key_present": bool(cfg.openai_api_key),
                    "openai_model": cfg.openai_model,
                },
                "timestamp": int(time.time() * 1000),
            }
            _log_path = Path(__file__).resolve().parents[3] / "debug-8c697b.log"
            with _log_path.open("a", encoding="utf-8") as _f:
                _f.write(json.dumps(_payload, ensure_ascii=True) + "\n")
        except Exception:
            pass
        # endregion
        if not cfg.openai_api_key:
            msg = "OPENAI_API_KEY no está configurada."
            raise ValueError(msg)
        try:
            from openai import OpenAI
        except ModuleNotFoundError as err:
            # region agent log
            try:
                _payload = {
                    "sessionId": "8c697b",
                    "runId": "post-fix",
                    "hypothesisId": "H14",
                    "location": "estimador-cag/app/services/llm_service.py:50",
                    "message": "openai_import_missing_try_fallback",
                    "data": {
                        "fallback_dir_exists": package_fallback_dir.is_dir(),
                        "fallback_dir": str(package_fallback_dir),
                    },
                    "timestamp": int(time.time() * 1000),
                }
                _log_path = Path(__file__).resolve().parents[3] / "debug-8c697b.log"
                with _log_path.open("a", encoding="utf-8") as _f:
                    _f.write(json.dumps(_payload, ensure_ascii=True) + "\n")
            except Exception:
                pass
            # endregion
            if package_fallback_dir.is_dir():
                site.addsitedir(str(package_fallback_dir))
                from openai import OpenAI
            else:
                raise err

        client = OpenAI(api_key=cfg.openai_api_key)
        completion = client.chat.completions.create(
            model=cfg.openai_model,
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
        )
        text = completion.choices[0].message.content or ""
        return text.strip()

    if not cfg.anthropic_api_key:
        msg = "ANTHROPIC_API_KEY no está configurada."
        raise ValueError(msg)
    try:
        from anthropic import Anthropic
    except ModuleNotFoundError as err:
        if package_fallback_dir.is_dir():
            site.addsitedir(str(package_fallback_dir))
            from anthropic import Anthropic
        else:
            raise err

    client = Anthropic(api_key=cfg.anthropic_api_key)
    msg = client.messages.create(
        model=cfg.anthropic_model,
        max_tokens=4096,
        system=system_prompt,
        messages=[{"role": "user", "content": user_prompt}],
    )
    parts: list[str] = []
    for block in msg.content:
        if block.type == "text":
            parts.append(block.text)
    text = "".join(parts).strip()
    return text
