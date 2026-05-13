from fastapi import FastAPI

from app.routers import estimations

app = FastAPI(
    title="Estimador CAG",
    description=(
        "API para generar estimaciones de software a partir de transcripciones de reuniones. "
        "El contexto histórico (ejemplos few-shot) viaja en el prompt del sistema — patrón CAG."
    ),
    version="0.1.0",
)

app.include_router(estimations.router, prefix="/api/v1")


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}
