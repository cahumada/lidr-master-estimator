"""
Interfaz conversacional (Streamlit) para el estimador CAG.

Ejecutar desde la raíz del proyecto estimador-cag:

    uv run streamlit run streamlit_app.py

Las API keys se cargan desde `.env` (ruta junto a este archivo) y, si existen,
desde `st.secrets` (p. ej. en Streamlit Cloud), sin hardcodear valores en código.
"""

from __future__ import annotations

import os
import sys
from pathlib import Path

import streamlit as st
from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

load_dotenv(ROOT / ".env")

from app.config import get_settings  # noqa: E402
from app.context.examples import ESTIMATION_EXAMPLES  # noqa: E402
from app.services.llm_service import build_system_prompt, stream_estimation  # noqa: E402


def _apply_streamlit_secrets_to_environ() -> None:
    try:
        secrets = st.secrets
    except Exception:
        return
    try:
        for key, value in secrets.items():
            if isinstance(value, dict):
                continue
            os.environ[str(key)] = str(value)
    except Exception:
        return


def _sidebar_cag_panel(system_prompt: str) -> None:
    st.sidebar.markdown("### Panel CAG (solo lectura)")
    st.sidebar.caption(
        "Misma configuración de contexto que el endpoint FastAPI (`build_system_prompt`)."
    )

    with st.sidebar.expander("System prompt activo", expanded=False):
        st.code(system_prompt, language="markdown")

    with st.sidebar.expander("Contexto estático (few-shot)", expanded=False):
        for i, ex in enumerate(ESTIMATION_EXAMPLES, start=1):
            st.markdown(f"**Ejemplo {i} — resumen**")
            st.text(ex["meeting_summary"])
            st.markdown(f"**Ejemplo {i} — estimación**")
            st.markdown(ex["estimation"])

    st.sidebar.markdown("---")
    st.sidebar.markdown("**Última respuesta**")
    lm = st.session_state.get("last_metrics") or {}
    if not lm:
        st.sidebar.info("Aún no hay llamadas en esta sesión.")
        return
    st.sidebar.metric("Modelo", str(lm.get("model", "—")))
    st.sidebar.caption(f"Proveedor: **{lm.get('provider', '—')}**")
    c1, c2 = st.sidebar.columns(2)
    with c1:
        in_tok = lm.get("input_tokens")
        st.metric("Tokens entrada", in_tok if in_tok is not None else "—")
    with c2:
        out_tok = lm.get("output_tokens")
        st.metric("Tokens salida", out_tok if out_tok is not None else "—")
    elapsed = lm.get("elapsed_seconds")
    st.sidebar.metric("Tiempo (s)", elapsed if elapsed is not None else "—")


def main() -> None:
    st.set_page_config(
        page_title="Estimador CAG",
        page_icon="📐",
        layout="wide",
        initial_sidebar_state="expanded",
    )

    _apply_streamlit_secrets_to_environ()
    get_settings.cache_clear()

    try:
        cfg = get_settings()
    except Exception as e:
        st.error(f"No se pudo cargar la configuración: {e}")
        st.stop()

    system_prompt = build_system_prompt()
    _sidebar_cag_panel(system_prompt)

    st.title("Estimador de software (CAG)")
    st.markdown(
        "Pega una **transcripción de reunión** o haz seguimiento en el chat. "
        "La respuesta se genera en **streaming** con el mismo system prompt que la API."
    )

    if "messages" not in st.session_state:
        st.session_state.messages = []
    if "last_metrics" not in st.session_state:
        st.session_state.last_metrics = {}

    key_ok = (
        cfg.llm_provider == "openai"
        and bool(cfg.openai_api_key)
        or cfg.llm_provider == "anthropic"
        and bool(cfg.anthropic_api_key)
    )
    if not key_ok:
        st.warning(
            "Falta la API key en `.env` o en **Secrets** de Streamlit. "
            f"Proveedor actual: **{cfg.llm_provider}**."
        )

    for msg in st.session_state.messages:
        with st.chat_message(msg["role"]):
            st.markdown(msg["content"])

    if prompt := st.chat_input("Pega aquí la transcripción o tu siguiente mensaje…"):
        st.session_state.messages.append({"role": "user", "content": prompt})
        with st.chat_message("user"):
            st.markdown(prompt)

        chat_payload = [
            {"role": m["role"], "content": m["content"]}
            for m in st.session_state.messages
        ]

        metrics: dict = {}
        stream_error: list[str] = []

        def token_stream():
            try:
                yield from stream_estimation(
                    chat_payload,
                    settings=cfg,
                    metrics_out=metrics,
                )
            except ValueError as err:
                stream_error.append(str(err))
                return
            except Exception as err:
                stream_error.append(f"Error al llamar al LLM: {err}")
                return

        with st.chat_message("assistant"):
            assistant_text = st.write_stream(token_stream)

        if metrics:
            st.session_state.last_metrics = metrics

        if stream_error:
            st.error(stream_error[0])
        elif assistant_text:
            st.session_state.messages.append(
                {"role": "assistant", "content": assistant_text},
            )


main()
