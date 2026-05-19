from __future__ import annotations

import base64
import site
from pathlib import Path
from typing import Any

from app.config import Settings, get_settings
from app.services.attachments import AttachmentPayload


def generate_estimation(
    *,
    system_prompt: str,
    user_prompt: str,
    settings: Settings | None = None,
) -> str:
    """Backward-compatible single-turn wrapper."""
    messages = [
        {"role": "system", "content": system_prompt},
        {"role": "user", "content": user_prompt},
    ]
    return generate_chat_estimation(messages=messages, settings=settings)


def generate_chat_estimation(
    *,
    messages: list[dict[str, str]],
    settings: Settings | None = None,
    attachments: list[AttachmentPayload] | None = None,
) -> str:
    cfg = settings or get_settings()
    if cfg.llm_provider == "openai":
        return _openai_chat_estimation(messages=messages, settings=cfg, attachments=attachments)
    return _anthropic_chat_estimation(messages=messages, settings=cfg, attachments=attachments)


def _openai_chat_estimation(
    *,
    messages: list[dict[str, str]],
    settings: Settings,
    attachments: list[AttachmentPayload] | None,
) -> str:
    if not settings.openai_api_key:
        raise ValueError("OPENAI_API_KEY no está configurada.")
    OpenAI = _load_openai()
    client = OpenAI(api_key=settings.openai_api_key)

    if attachments:
        file_ids: list[str] = []
        try:
            for attachment in attachments:
                uploaded = client.files.create(
                    file=(attachment.filename, attachment.data, attachment.content_type),
                    purpose="assistants",
                )
                file_ids.append(uploaded.id)
            response_input = _to_openai_response_input(messages=messages, file_ids=file_ids)
            response = client.responses.create(model=settings.openai_model, input=response_input)
            return (response.output_text or "").strip()
        finally:
            for file_id in file_ids:
                try:
                    client.files.delete(file_id)
                except Exception:
                    # Cleanup is best-effort only.
                    pass

    completion = client.chat.completions.create(model=settings.openai_model, messages=messages)
    text = completion.choices[0].message.content or ""
    return text.strip()


def _to_openai_response_input(
    *,
    messages: list[dict[str, str]],
    file_ids: list[str],
) -> list[dict[str, Any]]:
    response_input: list[dict[str, Any]] = []
    for idx, message in enumerate(messages):
        content: list[dict[str, Any]] = [{"type": "input_text", "text": message["content"]}]
        if idx == len(messages) - 1 and message["role"] == "user":
            for file_id in file_ids:
                content.append({"type": "input_file", "file_id": file_id})
        response_input.append({"role": message["role"], "content": content})
    return response_input


def _anthropic_chat_estimation(
    *,
    messages: list[dict[str, str]],
    settings: Settings,
    attachments: list[AttachmentPayload] | None,
) -> str:
    if not settings.anthropic_api_key:
        raise ValueError("ANTHROPIC_API_KEY no está configurada.")
    Anthropic = _load_anthropic()
    client = Anthropic(api_key=settings.anthropic_api_key)
    system = ""
    anthropic_messages: list[dict[str, Any]] = []
    for idx, message in enumerate(messages):
        if message["role"] == "system":
            system = message["content"]
            continue
        content: list[dict[str, Any]] = [{"type": "text", "text": message["content"]}]
        if attachments and idx == len(messages) - 1 and message["role"] == "user":
            for attachment in attachments:
                content.append(
                    {
                        "type": "document",
                        "source": {
                            "type": "base64",
                            "media_type": attachment.content_type or "application/pdf",
                            "data": base64.b64encode(attachment.data).decode("ascii"),
                        },
                    }
                )
        anthropic_messages.append({"role": message["role"], "content": content})

    msg = client.messages.create(
        model=settings.anthropic_model,
        max_tokens=4096,
        system=system,
        messages=anthropic_messages,
    )
    parts: list[str] = []
    for block in msg.content:
        if block.type == "text":
            parts.append(block.text)
    return "".join(parts).strip()


def _load_openai():
    try:
        from openai import OpenAI
    except ModuleNotFoundError as err:
        package_fallback_dir = Path(__file__).resolve().parents[2] / ".venv" / "Lib" / "site-packages"
        if package_fallback_dir.is_dir():
            site.addsitedir(str(package_fallback_dir))
            from openai import OpenAI
        else:
            raise err
    return OpenAI


def _load_anthropic():
    try:
        from anthropic import Anthropic
    except ModuleNotFoundError as err:
        package_fallback_dir = Path(__file__).resolve().parents[2] / ".venv" / "Lib" / "site-packages"
        if package_fallback_dir.is_dir():
            site.addsitedir(str(package_fallback_dir))
            from anthropic import Anthropic
        else:
            raise err
    return Anthropic
