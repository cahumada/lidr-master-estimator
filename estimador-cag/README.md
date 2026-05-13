# Estimador CAG

API **FastAPI** que genera estimaciones de software a partir de una transcripción de reunión.
Los ejemplos históricos viven en `app/context/examples.py` y se inyectan en el **system prompt**
(arquitectura de contexto en la petición, enfoque tipo **CAG / few-shot**).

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

### Interfaz Streamlit (chat + streaming)

En otra terminal (con el mismo `.env`):

```bash
uv run streamlit run streamlit_app.py
```

Abre la URL que muestra Streamlit (por defecto [http://localhost:8501](http://localhost:8501)). Las claves pueden venir de `.env` o de **Secrets** en Streamlit Cloud (no van en el código).

## Transcripción de ejemplo (para pruebas)

Puedes usar este texto como cuerpo JSON del campo `transcription` (el mismo escenario del ejercicio):

> En la reunión con el equipo de marketing, el cliente explicó que necesita una landing page con formulario de contacto, integración con su CRM actual (HubSpot), y una sección de blog con editor WYSIWYG. El plazo ideal sería tenerlo listo en 4 semanas. El diseño ya existe en Figma.

## Probar con curl

```bash
curl -X POST http://localhost:8000/api/v1/estimate ^
  -H "Content-Type: application/json" ^
  -d "{\"transcription\": \"En la reunión con el equipo de marketing, el cliente explicó que necesita una landing page con formulario de contacto, integración con su CRM actual (HubSpot), y una sección de blog con editor WYSIWYG. El plazo ideal sería tenerlo listo en 4 semanas. El diseño ya existe en Figma.\"}"
```

En PowerShell puedes usar `Invoke-RestMethod` o escapar las comillas según tu shell.

## Validación automática (local / CI)

Comprueba que la estructura de carpetas es la esperada y que la aplicación importa sin errores:

```bash
uv run python scripts/verify_structure.py
```

Tests (endpoint `/health` y flujo de `/estimate` con el LLM **mockeado**, sin API keys):

```bash
uv sync --extra dev
uv run pytest tests/ -q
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

## Estructura

```
app/
├── main.py              # FastAPI + /health + montaje de routers
├── config.py            # Pydantic Settings + .env
├── routers/estimations.py
├── services/llm_service.py
└── context/examples.py  # Few-shot estático
```

## Checklist del ejercicio

- Arranque: `uv run uvicorn app.main:app --reload`
- Claves solo en `.env`, no en código
- `GET /health` → 200
- `POST /api/v1/estimate` con `transcription` → JSON con `estimation`, `model`, `provider`
- Swagger en `/docs`
- `.env` listado en `.gitignore`
