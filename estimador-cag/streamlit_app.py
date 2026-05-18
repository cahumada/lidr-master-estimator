"""Interfaz de formulario (Streamlit) para el estimador CAG."""

from __future__ import annotations

import os
import sys
from pathlib import Path

import requests
import streamlit as st
from dotenv import load_dotenv
from pydantic import ValidationError

ROOT = Path(__file__).resolve().parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

load_dotenv(ROOT / ".env")

from app.schemas import DetailLevel, EstimationRequest, OutputFormat, ProjectType  # noqa: E402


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


def _post_estimation(request: EstimationRequest) -> dict:
    api_url = os.getenv("ESTIMATOR_API_URL", "http://localhost:8000/api/v1/estimate")
    prompt_version = os.getenv("ESTIMATOR_PROMPT_VERSION", "v1")
    response = requests.post(
        api_url,
        params={"prompt_version": prompt_version},
        json=request.model_dump(),
        timeout=90,
    )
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
        "Completa el formulario y envia una solicitud tipada al endpoint "
        "`POST /api/v1/estimate`."
    )
    st.caption(
        "Version de prompt activa: "
        f"`{os.getenv('ESTIMATOR_PROMPT_VERSION', 'v1')}` (via `ESTIMATOR_PROMPT_VERSION`)."
    )

    with st.form("estimation_form", clear_on_submit=False):
        description = st.text_area(
            "Descripcion del proyecto",
            height=180,
            help="Entre 20 y 2000 caracteres.",
        )
        project_type = st.selectbox(
            "Tipo de proyecto",
            options=list(ProjectType),
            format_func=lambda value: value.value,
        )
        detail_level = st.selectbox(
            "Nivel de detalle",
            options=list(DetailLevel),
            format_func=lambda value: value.value,
        )
        output_format = st.selectbox(
            "Formato de salida",
            options=list(OutputFormat),
            format_func=lambda value: value.value,
        )
        submitted = st.form_submit_button("Estimar")

    if not submitted:
        return

    try:
        payload = EstimationRequest(
            description=description,
            project_type=project_type,
            detail_level=detail_level,
            output_format=output_format,
        )
    except ValidationError as err:
        st.error("El formulario tiene errores de validacion.")
        st.code(str(err))
        return

    with st.spinner("Consultando el servicio de estimacion..."):
        try:
            data = _post_estimation(payload)
        except requests.HTTPError as err:
            response_text = err.response.text if err.response is not None else str(err)
            st.error(f"Error HTTP al invocar la API: {response_text}")
            return
        except requests.RequestException as err:
            st.error(f"No se pudo conectar al backend: {err}")
            return

    st.success("Estimacion generada.")
    st.caption(f"Prompt version: {data.get('prompt_version', 'n/a')}")
    st.markdown(data.get("text", ""))


main()
