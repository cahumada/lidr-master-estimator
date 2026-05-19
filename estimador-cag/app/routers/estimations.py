from __future__ import annotations

import re
from typing import Annotated, Literal

from fastapi import APIRouter, Depends, File, Form, HTTPException, Query, UploadFile, status

from app.config import Settings, get_settings
from app.prompts.loader import render_estimation_prompt, render_session_prompt
from app.schemas import EstimationRequest, EstimationResponse, SessionCreateResponse
from app.services.attachments import AttachmentPayload, extract_text_from_attachments
from app.services.llm_service import generate_chat_estimation, generate_estimation
from app.services.sessions import ProjectMetadata, SessionStore

router = APIRouter()
_session_store = SessionStore()

_KNOWN_TECHNOLOGIES = (
    "python",
    "fastapi",
    "streamlit",
    "django",
    "flask",
    "react",
    "vue",
    "angular",
    "node",
    "postgresql",
    "mysql",
    "mongodb",
    "redis",
    "docker",
    "kubernetes",
    "aws",
    "gcp",
    "azure",
)

def settings_dependency() -> Settings:
    settings = get_settings()
    _session_store.max_turns = settings.max_turns
    return settings


@router.post("/estimate", response_model=EstimationResponse)
def estimate(
    body: EstimationRequest,
    settings: Annotated[Settings, Depends(settings_dependency)],
    prompt_version: Annotated[Literal["v1", "v2"], Query()] = "v1",
) -> EstimationResponse:
    try:
        system_prompt, user_prompt = render_estimation_prompt(body, version=prompt_version)
        text = generate_estimation(system_prompt=system_prompt, user_prompt=user_prompt, settings=settings)
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=str(e),
        ) from e
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=f"Error al llamar al proveedor LLM: {e!s}",
        ) from e
    return EstimationResponse(text=text, prompt_version=prompt_version)


@router.post("/sessions", response_model=SessionCreateResponse)
def create_session(
    settings: Annotated[Settings, Depends(settings_dependency)],
) -> SessionCreateResponse:
    _ = settings
    session = _session_store.create_session()
    return SessionCreateResponse(session_id=session.session_id)


@router.get("/sessions/{session_id}/metadata", response_model=ProjectMetadata)
def get_session_metadata(session_id: str) -> ProjectMetadata:
    try:
        session = _session_store.ensure_session(session_id)
    except KeyError as err:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Session no encontrada: {session_id}",
        ) from err
    return session.project_metadata


@router.post("/sessions/{session_id}/estimate", response_model=EstimationResponse)
async def estimate_with_session(
    session_id: str,
    transcript: Annotated[str, Form(min_length=5)],
    settings: Annotated[Settings, Depends(settings_dependency)],
    attachments: Annotated[list[UploadFile] | None, File()] = None,
    prompt_version: Annotated[Literal["v1", "v2"], Query()] = "v2",
) -> EstimationResponse:
    try:
        session = _session_store.ensure_session(session_id)
    except KeyError as err:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Session no encontrada: {session_id}",
        ) from err

    parsed_attachments = await _read_attachments(attachments or [])
    user_transcript = transcript
    llm_attachments: list[AttachmentPayload] | None = None
    if parsed_attachments:
        if settings.attachment_handling_mode == "local":
            try:
                extracted = extract_text_from_attachments(parsed_attachments)
            except ValueError as err:
                raise HTTPException(status_code=status.HTTP_415_UNSUPPORTED_MEDIA_TYPE, detail=str(err)) from err
            if extracted:
                user_transcript = f"{transcript}\n\n{extracted}"
        else:
            llm_attachments = parsed_attachments

    system_prompt, user_prompt = render_session_prompt(
        transcript=user_transcript,
        project_metadata=session.project_metadata,
        prompt_version=prompt_version,
    )
    messages = session.history.to_messages_list(system_prompt=system_prompt, latest_user_message=user_prompt)

    try:
        answer = generate_chat_estimation(messages=messages, settings=settings, attachments=llm_attachments)
    except ValueError as err:
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail=str(err)) from err
    except Exception as err:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=f"Error al llamar al proveedor LLM: {err!s}",
        ) from err

    session.history.add_turn(user_prompt, answer)
    _update_project_metadata(session.project_metadata, transcript, answer)
    return EstimationResponse(text=answer, prompt_version=prompt_version)


async def _read_attachments(attachments: list[UploadFile]) -> list[AttachmentPayload]:
    parsed: list[AttachmentPayload] = []
    for attachment in attachments:
        filename = attachment.filename or "attachment"
        payload = AttachmentPayload(
            filename=filename,
            content_type=attachment.content_type or "application/octet-stream",
            data=await attachment.read(),
        )
        parsed.append(payload)
    return parsed


def _update_project_metadata(metadata: ProjectMetadata, transcript: str, answer: str) -> None:
    combined = f"{transcript}\n{answer}"
    if not metadata.project_name:
        extracted_name = _extract_project_name(combined)
        if extracted_name:
            metadata.project_name = extracted_name

    if metadata.assumed_team_size is None:
        team_size = _extract_assumed_team_size(combined)
        if team_size:
            metadata.assumed_team_size = team_size

    technologies = _extract_mentioned_technologies(combined)
    if technologies:
        metadata.mentioned_technologies = sorted(
            {tech.lower() for tech in metadata.mentioned_technologies + technologies}
        )

    scope = _extract_scope(transcript)
    if scope:
        metadata.agreed_scope = scope


def _extract_project_name(text: str) -> str | None:
    patterns = (
        r"(?:proyecto|projecto)\s+([A-Z][\w\-]+)",
        r"nombre del proyecto[:\s]+([A-Z][\w\-]+)",
        r"proyecto\s+\"([^\"]+)\"",
    )
    for pattern in patterns:
        match = re.search(pattern, text, flags=re.IGNORECASE)
        if match:
            return match.group(1).strip()
    return None


def _extract_assumed_team_size(text: str) -> int | None:
    match = re.search(
        r"(\d{1,2})\s+(?:desarrolladores|devs|personas|integrantes|engineers)",
        text,
        flags=re.IGNORECASE,
    )
    if match:
        return int(match.group(1))
    return None


def _extract_mentioned_technologies(text: str) -> list[str]:
    lowered = text.lower()
    found = [tech for tech in _KNOWN_TECHNOLOGIES if re.search(rf"\b{re.escape(tech)}\b", lowered)]
    return sorted(set(found))


def _extract_scope(transcript: str) -> str | None:
    patterns = (
        r"(?:alcance|scope)\s*[:\-]\s*(.+)",
        r"(?:incluye|include)\s+(.+)",
    )
    for pattern in patterns:
        match = re.search(pattern, transcript, flags=re.IGNORECASE)
        if match:
            return match.group(1).strip()[:400]
    short = transcript.strip()
    if short:
        return short[:400]
    return None
