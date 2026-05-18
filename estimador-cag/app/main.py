import json
import os
import time
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.responses import RedirectResponse

from app.routers import estimations

_LOG_PATH = Path(__file__).resolve().parents[2] / "debug-8c697b.log"


# region agent log
def _debug_log(hypothesis_id: str, message: str, data: dict | None = None) -> None:
    try:
        payload = {
            "sessionId": "8c697b",
            "runId": "pre-fix",
            "hypothesisId": hypothesis_id,
            "location": "estimador-cag/app/main.py:1",
            "message": message,
            "data": data or {},
            "timestamp": int(time.time() * 1000),
        }
        with _LOG_PATH.open("a", encoding="utf-8") as f:
            f.write(json.dumps(payload, ensure_ascii=True) + "\n")
    except Exception:
        pass


_debug_log("H4", "app_main_imported", {"cwd": os.getcwd(), "pid": os.getpid()})
# endregion

app = FastAPI(
    title="Estimador CAG",
    description=(
        "API para generar estimaciones de software a partir de transcripciones de reuniones. "
        "El contexto histórico (ejemplos few-shot) viaja en el prompt del sistema — patrón CAG."
    ),
    version="0.1.0",
)

app.include_router(estimations.router, prefix="/api/v1")


@app.middleware("http")
async def _debug_requests(request: Request, call_next):
    # region agent log
    _debug_log(
        "H8",
        "request_received",
        {"method": request.method, "path": request.url.path, "pid": os.getpid()},
    )
    # endregion
    response = await call_next(request)
    # region agent log
    _debug_log(
        "H8",
        "request_completed",
        {"path": request.url.path, "status_code": response.status_code},
    )
    # endregion
    return response


@app.on_event("startup")
def _debug_startup() -> None:
    # region agent log
    _debug_log("H6", "startup_event", {"pid": os.getpid(), "cwd": os.getcwd()})
    # endregion


@app.on_event("shutdown")
def _debug_shutdown() -> None:
    # region agent log
    _debug_log("H7", "shutdown_event", {"pid": os.getpid()})
    # endregion


@app.get("/", include_in_schema=False)
def root() -> RedirectResponse:
    return RedirectResponse(url="/docs", status_code=307)


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}
