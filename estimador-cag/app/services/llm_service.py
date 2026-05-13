from __future__ import annotations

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
