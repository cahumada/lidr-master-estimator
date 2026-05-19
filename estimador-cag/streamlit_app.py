"""Interfaz de formulario (Streamlit) para el estimador CAG."""

from __future__ import annotations

import os
import sys
from pathlib import Path

import requests
import streamlit as st
from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

load_dotenv(ROOT / ".env")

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


def _api_base_url() -> str:
    base = os.getenv("ESTIMATOR_API_BASE_URL", "http://localhost:8000/api/v1")
    return base.rstrip("/")


def _create_session() -> str:
    response = requests.post(f"{_api_base_url()}/sessions", timeout=30)
    response.raise_for_status()
    return response.json()["session_id"]


def _estimate_with_session(
    *,
    session_id: str,
    transcript: str,
    attachments: list,
    prompt_version: str,
) -> dict:
    files = [
        ("attachments", (file.name, file.getvalue(), file.type or "application/octet-stream"))
        for file in attachments
    ]
    response = requests.post(
        f"{_api_base_url()}/sessions/{session_id}/estimate",
        params={"prompt_version": prompt_version},
        data={"transcript": transcript},
        files=files or None,
        timeout=120,
    )
    response.raise_for_status()
    return response.json()


def _fetch_metadata(session_id: str) -> dict:
    response = requests.get(f"{_api_base_url()}/sessions/{session_id}/metadata", timeout=30)
    response.raise_for_status()
    return response.json()


def main() -> None:
    st.set_page_config(
        page_title="Estimador CAG",
        page_icon="📐",
        layout="wide",
        initial_sidebar_state="collapsed",
    )

    _apply_streamlit_secrets_to_environ()

    st.title("Estimador de software (CAG)")
    st.markdown(
        "Sesion multi-turno con memoria en proceso y ventana deslizante de historial."
    )
    st.caption(
        "Version de prompt activa: "
        f"`{os.getenv('ESTIMATOR_PROMPT_VERSION', 'v2')}` (via `ESTIMATOR_PROMPT_VERSION`)."
    )

    if "session_id" not in st.session_state:
        st.session_state.session_id = _create_session()
    if "messages" not in st.session_state:
        st.session_state.messages = []
    if "project_metadata" not in st.session_state:
        st.session_state.project_metadata = {}

    col1, col2 = st.columns([3, 1])
    with col1:
        st.caption(f"Session ID: `{st.session_state.session_id}`")
    with col2:
        if st.button("Nueva conversación", use_container_width=True):
            st.session_state.session_id = _create_session()
            st.session_state.messages = []
            st.session_state.project_metadata = {}
            st.rerun()

    with st.sidebar:
        st.subheader("Project metadata")
        if st.session_state.project_metadata:
            st.json(st.session_state.project_metadata)
        else:
            st.caption("Aun sin metadata capturada.")

    for message in st.session_state.messages:
        with st.chat_message(message["role"]):
            st.markdown(message["content"])

    transcript = st.chat_input("Pega aquí la transcripción o el siguiente turno...")
    attachments = st.file_uploader(
        "Adjuntos (PDF/DOCX, opcional)",
        type=["pdf", "docx"],
        accept_multiple_files=True,
    )

    if not transcript:
        return

    st.session_state.messages.append({"role": "user", "content": transcript})
    with st.chat_message("user"):
        st.markdown(transcript)

    prompt_version = os.getenv("ESTIMATOR_PROMPT_VERSION", "v2")
    with st.chat_message("assistant"):
        with st.spinner("Consultando el servicio de estimacion..."):
            try:
                data = _estimate_with_session(
                    session_id=st.session_state.session_id,
                    transcript=transcript,
                    attachments=attachments or [],
                    prompt_version=prompt_version,
                )
                metadata = _fetch_metadata(st.session_state.session_id)
            except requests.HTTPError as err:
                response_text = err.response.text if err.response is not None else str(err)
                st.error(f"Error HTTP al invocar la API: {response_text}")
                return
            except requests.RequestException as err:
                st.error(f"No se pudo conectar al backend: {err}")
                return

        answer = data.get("text", "")
        st.markdown(answer)
        st.caption(f"Prompt version: {data.get('prompt_version', 'n/a')}")
        st.session_state.messages.append({"role": "assistant", "content": answer})
        st.session_state.project_metadata = metadata


main()
