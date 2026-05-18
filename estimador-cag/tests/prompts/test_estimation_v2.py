from app.prompts.loader import render_estimation_prompt
from app.schemas import DetailLevel, EstimationRequest, OutputFormat, ProjectType


def _request() -> EstimationRequest:
    return EstimationRequest(
        description=(
            "Portal web para tramites internos con aprobaciones, auditoria y reportes "
            "operativos mensuales."
        ),
        project_type=ProjectType.INTERNAL_TOOL,
        detail_level=DetailLevel.DETAILED,
        output_format=OutputFormat.PHASES_TABLE,
    )


def test_v2_system_contains_assumption_check_instruction() -> None:
    system, _ = render_estimation_prompt(_request(), version="v2")
    assert 'Always include an "Assumption check" section.' in system


def test_v2_user_template_uses_markdown_project_description() -> None:
    request = _request()
    _, user = render_estimation_prompt(request, version="v2")
    assert "## Project description" in user
    assert request.description in user
