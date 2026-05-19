from pathlib import Path

from jinja2 import Environment, FileSystemLoader, StrictUndefined

from app.schemas import EstimationRequest
from app.services.sessions import ProjectMetadata

PROMPTS_ROOT = Path(__file__).resolve().parent

_env = Environment(
    loader=FileSystemLoader(str(PROMPTS_ROOT)),
    undefined=StrictUndefined,
    trim_blocks=True,
    lstrip_blocks=True,
)


def render_estimation_prompt(
    request: EstimationRequest,
    version: str = "v1",
    project_metadata: ProjectMetadata | None = None,
) -> tuple[str, str]:
    metadata_block = project_metadata.to_prompt_block() if project_metadata else ""
    context = {
        "description": request.description,
        "project_type": request.project_type.value,
        "detail_level": request.detail_level.value,
        "output_format": request.output_format.value,
        "project_metadata_block": metadata_block,
    }
    system = _env.get_template(f"estimation/{version}/system.j2").render(**context).strip()
    user = _env.get_template(f"estimation/{version}/user.j2").render(**context).strip()
    return system, user


def render_session_prompt(
    *,
    transcript: str,
    project_metadata: ProjectMetadata,
    prompt_version: str = "v2",
) -> tuple[str, str]:
    context = {
        "transcript": transcript,
        "project_metadata_block": project_metadata.to_prompt_block(),
        "prompt_version": prompt_version,
    }
    system = _env.get_template("session/system.j2").render(**context).strip()
    user = _env.get_template("session/user.j2").render(**context).strip()
    return system, user
