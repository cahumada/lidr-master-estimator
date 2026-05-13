from __future__ import annotations

import time
from collections.abc import Iterator
from typing import Any

from anthropic import Anthropic
from openai import OpenAI

from app.config import Settings, get_settings
from app.context.examples import ESTIMATION_EXAMPLES


def _format_examples_for_prompt() -> str:
    blocks: list[str] = []
    for i, ex in enumerate(ESTIMATION_EXAMPLES, start=1):
        blocks.append(
            f"### Ejemplo {i} — resumen de reunión\n{ex['meeting_summary'].strip()}\n\n"
            f"### Ejemplo {i} — estimación de referencia\n{ex['estimation'].strip()}"
        )
    return "\n\n---\n\n".join(blocks)


def build_system_prompt() -> str:
    examples = _format_examples_for_prompt()
    return f"""Eres un estimador de proyectos de software senior.

Tu trabajo es leer la transcripción de una reunión con el cliente y producir una estimación
detallada en español, siguiendo el estilo y nivel de detalle de los ejemplos siguientes.
Debes desglosar tareas con horas (aproximadas), indicar total de horas, equipo recomendado
y duración estimada en semanas cuando aplique.

Los ejemplos son referencias de formato y rigor — adapta el contenido al nuevo caso concreto.

## Ejemplos de estimaciones previas (few-shot)

{examples}

## Instrucciones finales
- Responde únicamente con la estimación solicitada (Markdown), sin preámbulos meta.
- Sé explícito con supuestos si la transcripción es ambigua.
- Mantén coherencia numérica (las horas por tarea deben cuadrar razonablemente con el total).
"""


def generate_estimation(transcription: str, settings: Settings | None = None) -> tuple[str, str, str]:
    """Devuelve (texto_estimación, modelo_usado, proveedor)."""
    cfg = settings or get_settings()
    system = build_system_prompt()

    if cfg.llm_provider == "openai":
        if not cfg.openai_api_key:
            msg = "OPENAI_API_KEY no está configurada."
            raise ValueError(msg)
        client = OpenAI(api_key=cfg.openai_api_key)
        completion = client.chat.completions.create(
            model=cfg.openai_model,
            messages=[
                {"role": "system", "content": system},
                {"role": "user", "content": transcription.strip()},
            ],
        )
        text = completion.choices[0].message.content or ""
        return text.strip(), cfg.openai_model, "openai"

    if not cfg.anthropic_api_key:
        msg = "ANTHROPIC_API_KEY no está configurada."
        raise ValueError(msg)
    client = Anthropic(api_key=cfg.anthropic_api_key)
    msg = client.messages.create(
        model=cfg.anthropic_model,
        max_tokens=4096,
        system=system,
        messages=[{"role": "user", "content": transcription.strip()}],
    )
    parts: list[str] = []
    for block in msg.content:
        if block.type == "text":
            parts.append(block.text)
    text = "".join(parts).strip()
    return text, cfg.anthropic_model, "anthropic"


def _init_metrics(cfg: Settings, metrics_out: dict[str, Any] | None) -> None:
    if metrics_out is None:
        return
    metrics_out.clear()
    metrics_out["provider"] = cfg.llm_provider
    metrics_out["model"] = (
        cfg.openai_model if cfg.llm_provider == "openai" else cfg.anthropic_model
    )
    metrics_out["input_tokens"] = None
    metrics_out["output_tokens"] = None
    metrics_out["elapsed_seconds"] = None


def stream_estimation(
    chat_messages: list[dict[str, str]],
    *,
    settings: Settings | None = None,
    metrics_out: dict[str, Any] | None = None,
) -> Iterator[str]:
    """
    Genera la respuesta del estimador en fragmentos de texto (streaming).

    `chat_messages` son mensajes user/assistant en orden, sin el system (se añade el mismo
    CAG que el endpoint FastAPI vía `build_system_prompt()`).
    """
    cfg = settings or get_settings()
    system = build_system_prompt()
    _init_metrics(cfg, metrics_out)
    t0 = time.perf_counter()

    if cfg.llm_provider == "openai":
        if not cfg.openai_api_key:
            msg = "OPENAI_API_KEY no está configurada."
            raise ValueError(msg)
        client = OpenAI(api_key=cfg.openai_api_key)
        stream = client.chat.completions.create(
            model=cfg.openai_model,
            messages=[
                {"role": "system", "content": system},
                *chat_messages,
            ],
            stream=True,
            stream_options={"include_usage": True},
        )
        for chunk in stream:
            if chunk.choices:
                delta = chunk.choices[0].delta
                if delta.content:
                    yield delta.content
            if chunk.usage is not None and metrics_out is not None:
                metrics_out["input_tokens"] = chunk.usage.prompt_tokens
                metrics_out["output_tokens"] = chunk.usage.completion_tokens
        if metrics_out is not None:
            metrics_out["elapsed_seconds"] = round(time.perf_counter() - t0, 3)
        return

    if not cfg.anthropic_api_key:
        msg = "ANTHROPIC_API_KEY no está configurada."
        raise ValueError(msg)
    client = Anthropic(api_key=cfg.anthropic_api_key)
    with client.messages.stream(
        model=cfg.anthropic_model,
        max_tokens=4096,
        system=system,
        messages=chat_messages,
    ) as stream:
        for text in stream.text_stream:
            yield text
        final = stream.get_final_message()
        if metrics_out is not None and final.usage:
            metrics_out["input_tokens"] = final.usage.input_tokens
            metrics_out["output_tokens"] = final.usage.output_tokens
        if metrics_out is not None:
            metrics_out["elapsed_seconds"] = round(time.perf_counter() - t0, 3)
