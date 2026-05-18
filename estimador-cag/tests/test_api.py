from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_health_returns_200() -> None:
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_estimate_uses_llm_service(monkeypatch) -> None:
    def fake_render(request, version="v1"):
        assert request.project_type.value == "web_saas"
        assert version == "v1"
        return ("system prompt de prueba", "user prompt de prueba")

    def fake_generate(*, system_prompt: str, user_prompt: str, settings=None):
        assert "system prompt" in system_prompt
        assert "user prompt" in user_prompt
        return "## Estimacion de prueba\nOK"

    monkeypatch.setattr(
        "app.routers.estimations.generate_estimation",
        fake_generate,
    )
    monkeypatch.setattr(
        "app.routers.estimations.render_estimation_prompt",
        fake_render,
    )

    body = {
        "description": "Necesitamos un SaaS con onboarding de empresas y plan de suscripcion.",
        "project_type": "web_saas",
        "detail_level": "medium",
        "output_format": "line_items",
    }
    response = client.post("/api/v1/estimate", json=body)
    assert response.status_code == 200
    data = response.json()
    assert data["prompt_version"] == "v1"
    assert "Estimacion de prueba" in data["text"]


def test_estimate_rejects_short_description() -> None:
    response = client.post(
        "/api/v1/estimate",
        json={
            "description": "corto",
            "project_type": "web_saas",
            "detail_level": "summary",
            "output_format": "narrative",
        },
    )
    assert response.status_code == 422


def test_estimate_accepts_prompt_version_v2(monkeypatch) -> None:
    def fake_render(request, version="v1"):
        assert version == "v2"
        return ("system v2", "user v2")

    def fake_generate(*, system_prompt: str, user_prompt: str, settings=None):
        assert system_prompt == "system v2"
        assert user_prompt == "user v2"
        return "Estimacion v2"

    monkeypatch.setattr("app.routers.estimations.render_estimation_prompt", fake_render)
    monkeypatch.setattr("app.routers.estimations.generate_estimation", fake_generate)

    body = {
        "description": "App mobile para reservas con pagos y panel de administracion.",
        "project_type": "mobile_app",
        "detail_level": "summary",
        "output_format": "narrative",
    }
    response = client.post("/api/v1/estimate?prompt_version=v2", json=body)
    assert response.status_code == 200
    assert response.json()["prompt_version"] == "v2"
