# Estimador CAG - session 05

API **FastAPI** + cliente **Streamlit** para estimación multi-turno con memoria de sesión.

## Qué se implementó

- `POST /api/v1/sessions` crea una sesión y devuelve `session_id`.
- `POST /api/v1/sessions/{session_id}/estimate` recibe `multipart/form-data` con:
  - `transcript` (string)
  - `attachments` (lista opcional de archivos)
- `GET /api/v1/sessions/{session_id}/metadata` devuelve `project_metadata` actual.
- Historial por sesión con ventana deslizante (`MAX_TURNS`, por defecto 6), preservando el mensaje `system`.
- `project_metadata` separado del historial conversacional e inyectado en el prompt `system` en cada turno.

## Camino de adjuntos elegido

Se implementaron **ambos caminos**, seleccionables por `.env`:

- `ATTACHMENT_HANDLING_MODE=local`
  - Extrae texto localmente de PDF (`pypdf`) y DOCX (`python-docx`).
  - Concatena al transcript con separadores:
    `--- attachment: archivo.pdf ---`
- `ATTACHMENT_HANDLING_MODE=multimodal`
  - Envía adjuntos al proveedor LLM como contenido multimodal (OpenAI Files API / Anthropic document blocks).

Motivo: permite comparar costo/simplicidad del modo multimodal contra control y portabilidad del modo local sin cambiar código del cliente.

## Extracción de project_metadata

Se usa **heurística** (sin segunda llamada al LLM):

- Nombre del proyecto por patrones (`proyecto X`, `nombre del proyecto: X`).
- Tamaño de equipo por regex (`N desarrolladores/devs/personas`).
- Tecnologías mencionadas por detección de keywords.
- Alcance acordado por patrones (`alcance: ...`) y fallback al propio transcript.

Motivo: menor costo y latencia para esta fase.

## Configuración

1. Copia `.env.example` a `.env`.
2. Completa credenciales del proveedor LLM.

Variables principales:

- `LLM_PROVIDER=openai|anthropic`
- `OPENAI_API_KEY`, `OPENAI_MODEL`
- `ANTHROPIC_API_KEY`, `ANTHROPIC_MODEL`
- `MAX_TURNS=6`
- `ATTACHMENT_HANDLING_MODE=local|multimodal`
- `ESTIMATOR_API_BASE_URL=http://localhost:8000/api/v1`
- `ESTIMATOR_PROMPT_VERSION=v2`

## Arranque

Desde `estimador-cag/`:

```bash
uv sync --extra dev
uv run uvicorn app.main:app --reload
```

En otra terminal:

```bash
uv run streamlit run streamlit_app.py
```

## Tests

```bash
uv run pytest tests/ -q
```

Incluye pruebas de integración con `httpx.AsyncClient` para:

- Encadenar peticiones sobre la misma sesión y validar `project_metadata`.
- Adjuntar PDF y verificar que el contenido extraído impacta el prompt efectivo.
- Enviar 8 turnos y validar que el historial no excede `MAX_TURNS`.
