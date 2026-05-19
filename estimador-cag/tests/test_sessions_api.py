from __future__ import annotations

import asyncio

import httpx
import pytest

from app.main import app
from app.routers import estimations
from app.services.sessions import ProjectMetadata


@pytest.fixture(autouse=True)
def _reset_store() -> None:
    estimations._session_store.reset(max_turns=6)


def test_session_updates_project_metadata_across_turns(monkeypatch) -> None:
    def fake_generate(*, messages, settings=None, attachments=None):
        _ = settings, attachments
        last_user = messages[-1]["content"]
        if "Proyecto Atlas" in last_user:
            return "Equipo recomendado: 4 desarrolladores. Stack sugerido: FastAPI + React."
        return "Mantener PostgreSQL y Redis para escalar."

    monkeypatch.setattr("app.routers.estimations.generate_chat_estimation", fake_generate)

    async def scenario() -> None:
        transport = httpx.ASGITransport(app=app)
        async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
            session_resp = await client.post("/api/v1/sessions")
            assert session_resp.status_code == 200
            session_id = session_resp.json()["session_id"]

            first = await client.post(
                f"/api/v1/sessions/{session_id}/estimate",
                data={"transcript": "El Proyecto Atlas sera una app con FastAPI y React."},
            )
            assert first.status_code == 200

            second = await client.post(
                f"/api/v1/sessions/{session_id}/estimate",
                data={"transcript": "Agregar PostgreSQL, Redis y alertas."},
            )
            assert second.status_code == 200

            metadata_resp = await client.get(f"/api/v1/sessions/{session_id}/metadata")
            assert metadata_resp.status_code == 200
            metadata = ProjectMetadata.model_validate(metadata_resp.json())
            assert metadata.project_name == "Atlas"
            assert metadata.assumed_team_size == 4
            assert "fastapi" in metadata.mentioned_technologies
            assert "react" in metadata.mentioned_technologies
            assert metadata.agreed_scope is not None

    asyncio.run(scenario())


def test_pdf_attachment_changes_effective_prompt(monkeypatch) -> None:
    captured_user_messages: list[str] = []

    def fake_extract(attachments):
        assert attachments and attachments[0].filename == "spec.pdf"
        return "--- attachment: spec.pdf ---\nRequisito clave: usar Kafka."

    def fake_generate(*, messages, settings=None, attachments=None):
        _ = settings, attachments
        captured_user_messages.append(messages[-1]["content"])
        return "Estimacion con adjunto procesado."

    monkeypatch.setattr("app.routers.estimations.extract_text_from_attachments", fake_extract)
    monkeypatch.setattr("app.routers.estimations.generate_chat_estimation", fake_generate)

    async def scenario() -> None:
        transport = httpx.ASGITransport(app=app)
        async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
            session_id = (await client.post("/api/v1/sessions")).json()["session_id"]
            response = await client.post(
                f"/api/v1/sessions/{session_id}/estimate",
                data={"transcript": "Necesitamos una plataforma de eventos."},
                files={"attachments": ("spec.pdf", b"%PDF-1.4 fake", "application/pdf")},
            )
            assert response.status_code == 200
            assert captured_user_messages
            assert "attachment: spec.pdf" in captured_user_messages[-1]
            assert "Kafka" in captured_user_messages[-1]

    asyncio.run(scenario())


def test_sliding_window_never_exceeds_max_turns(monkeypatch) -> None:
    seen_message_lengths: list[int] = []
    estimations._session_store.max_turns = 6

    def fake_generate(*, messages, settings=None, attachments=None):
        _ = settings, attachments
        seen_message_lengths.append(len(messages))
        return "Respuesta turno."

    monkeypatch.setattr("app.routers.estimations.generate_chat_estimation", fake_generate)

    async def scenario() -> None:
        transport = httpx.ASGITransport(app=app)
        async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
            session_id = (await client.post("/api/v1/sessions")).json()["session_id"]
            for index in range(8):
                resp = await client.post(
                    f"/api/v1/sessions/{session_id}/estimate",
                    data={"transcript": f"Turno {index + 1}: requisitos y alcance."},
                )
                assert resp.status_code == 200

    asyncio.run(scenario())

    assert seen_message_lengths
    assert max(seen_message_lengths) <= 14  # system + (6 turnos * 2) + user actual
