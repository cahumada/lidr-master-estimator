from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_health_returns_200() -> None:
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_estimate_uses_llm_service(monkeypatch) -> None:
    def fake_generate(transcription: str, settings=None):
        assert len(transcription) >= 10
        return ("## Estimación de prueba\nOK", "gpt-4o-mini", "openai")

    monkeypatch.setattr(
        "app.routers.estimations.generate_estimation",
        fake_generate,
    )

    body = {
        "transcription": (
            "En la reunión se acordó un MVP con login y listado de pedidos "
            "para validar el mercado en seis semanas."
        ),
    }
    response = client.post("/api/v1/estimate", json=body)
    assert response.status_code == 200
    data = response.json()
    assert data["provider"] == "openai"
    assert data["model"] == "gpt-4o-mini"
    assert "Estimación de prueba" in data["estimation"]


def test_estimate_rejects_short_transcription() -> None:
    response = client.post("/api/v1/estimate", json={"transcription": "corto"})
    assert response.status_code == 422
