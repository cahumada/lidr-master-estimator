# Estimador CAG

API **FastAPI** + cliente **Streamlit** para estimar proyectos de software con formulario tipado.
El prompt se renderiza con **Jinja2** desde templates versionados (`v1`) en lugar de vivir en
f-strings dentro del endpoint.

## Entrega pre-session-04

Esta versión cubre los puntos solicitados del ejercicio:

- **Parte 1 (schemas + formulario):** `EstimationRequest/EstimationResponse` en `app/schemas.py` y formulario tipado en `streamlit_app.py`.
- **Parte 2 (prompts Jinja2):** loader con `StrictUndefined` y templates en `app/prompts/estimation/v1/`.
- **Parte 3 (refactor endpoint):** `POST /api/v1/estimate` usa prompts `system` + `user` y responde `text` + `prompt_version`.
- **Parte 4 (tests de template):** tests en `tests/prompts/` sin llamadas externas.
- **Bonus:** soporte de versiones de prompt con `?prompt_version=v1|v2`.

## Requisitos

- [uv](https://github.com/astral-sh/uv) y Python ≥ 3.11

## Configuración

1. Copia `.env.example` a `.env`.
2. Define `LLM_PROVIDER` (`openai` o `anthropic`) y la API key correspondiente.
3. Opcional: ajusta `OPENAI_MODEL` o `ANTHROPIC_MODEL`.

Las claves **solo** deben existir en `.env` (el archivo está en `.gitignore`).

## Arranque

Desde este directorio (`estimador-cag/`):

```bash
uv sync
uv run uvicorn app.main:app --reload
```

Documentación interactiva: [http://localhost:8000/docs](http://localhost:8000/docs)

> Nota: para evitar inconsistencias de entorno, ejecuta backend y frontend desde `estimador-cag/`.

### Interfaz Streamlit (formulario tipado)

En otra terminal (con el mismo `.env`):

```bash
uv run streamlit run streamlit_app.py
```

Abre la URL que muestra Streamlit (por defecto [http://localhost:8501](http://localhost:8501)).
El formulario genera un `EstimationRequest` y llama al backend.

Si el backend no corre en `http://localhost:8000`, exporta:

```bash
ESTIMATOR_API_URL=http://<host>:<port>/api/v1/estimate
```

Para seleccionar version de prompt desde Streamlit:

```bash
ESTIMATOR_PROMPT_VERSION=v2
```

## Request de ejemplo (para pruebas)

```json
{
  "description": "Necesitamos un SaaS web para gestionar tickets internos, con roles por equipo, panel de métricas y notificaciones por email.",
  "project_type": "web_saas",
  "detail_level": "medium",
  "output_format": "line_items"
}
```

## Probar con curl

```bash
curl -X POST http://localhost:8000/api/v1/estimate ^
  -H "Content-Type: application/json" ^
  -d "{\"description\":\"Necesitamos un SaaS web para gestionar tickets internos, con roles por equipo, panel de métricas y notificaciones por email.\",\"project_type\":\"web_saas\",\"detail_level\":\"medium\",\"output_format\":\"line_items\"}"
```

En PowerShell puedes usar `Invoke-RestMethod` o escapar las comillas según tu shell.

Con version de prompt:

```bash
curl -X POST "http://localhost:8000/api/v1/estimate?prompt_version=v2" ^
  -H "Content-Type: application/json" ^
  -d "{\"description\":\"Necesitamos un SaaS web para gestionar tickets internos, con roles por equipo, panel de métricas y notificaciones por email.\",\"project_type\":\"web_saas\",\"detail_level\":\"medium\",\"output_format\":\"line_items\"}"
```

## Validación automática (local / CI)

Comprueba que la estructura de carpetas es la esperada y que la aplicación importa sin errores:

```bash
uv run python scripts/verify_structure.py
```

Tests (endpoint + templates Jinja2, sin tocar APIs externas):

```bash
uv sync --extra dev
uv run pytest tests/ -q
```

Para correr solo tests de prompts:

```bash
uv run pytest tests/prompts/ -q
```

En GitHub Actions, el workflow `.github/workflows/estimador-cag-ci.yml` ejecuta estas comprobaciones cuando cambian archivos bajo `estimador-cag/`.

## Variables de entorno

| Variable | Descripción |
|----------|-------------|
| `LLM_PROVIDER` | `openai` o `anthropic` |
| `OPENAI_API_KEY` | Key OpenAI (si usas OpenAI) |
| `OPENAI_MODEL` | Por defecto `gpt-4o-mini` |
| `ANTHROPIC_API_KEY` | Key Anthropic (si usas Anthropic) |
| `ANTHROPIC_MODEL` | Por defecto `claude-haiku-4-5` (ajusta si tu cuenta usa otro identificador de modelo) |
| `ESTIMATOR_API_URL` | URL del endpoint usada por Streamlit |

## Estructura

```
app/
├── main.py              # FastAPI + /health + montaje de routers
├── config.py            # Pydantic Settings + .env
├── schemas.py           # Contrato tipado EstimationRequest/Response
├── prompts/
│   ├── loader.py        # Render con Jinja2 + StrictUndefined
│   └── estimation/
│       ├── v1/          # Prompt base
│       └── v2/          # Variacion deliberada (tono/estructura)
├── routers/estimations.py
├── services/llm_service.py
└── context/examples.py  # Histórico sesión 03 (no usado por v1)
```

## Checklist del ejercicio

- Arranque: `uv run uvicorn app.main:app --reload`
- Claves solo en `.env`, no en código
- `GET /health` → 200
- `POST /api/v1/estimate` con `EstimationRequest` → JSON con `text`, `prompt_version`
- Bonus: `?prompt_version=v1|v2`
- Swagger en `/docs`
- `.env` listado en `.gitignore`
- Rama de entrega: `pre-session-04`
