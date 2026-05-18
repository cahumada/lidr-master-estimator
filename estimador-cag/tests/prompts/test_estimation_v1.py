from app.prompts.loader import render_estimation_prompt
from app.schemas import DetailLevel, EstimationRequest, OutputFormat, ProjectType


def _request(
    *,
    output_format: OutputFormat = OutputFormat.PHASES_TABLE,
    detail_level: DetailLevel = DetailLevel.MEDIUM,
) -> EstimationRequest:
    return EstimationRequest(
        description=(
            "Plataforma interna para gestionar soporte con SLA, adjuntos y tablero "
            "de seguimiento para operaciones."
        ),
        project_type=ProjectType.INTERNAL_TOOL,
        detail_level=detail_level,
        output_format=output_format,
    )


def test_render_includes_project_description_inside_block() -> None:
    request = _request()
    _, user = render_estimation_prompt(request)
    assert "<project_description>" in user
    assert request.description in user
    assert "</project_description>" in user


def test_render_changes_instructions_by_output_format() -> None:
    phases_request = _request(output_format=OutputFormat.PHASES_TABLE)
    system_phases, _ = render_estimation_prompt(phases_request)
    assert "phases_table" in system_phases
    assert "confidence_pct" in system_phases

    narrative_request = _request(output_format=OutputFormat.NARRATIVE)
    system_narrative, _ = render_estimation_prompt(narrative_request)
    assert "Output format mode: narrative." in system_narrative
    assert "phases_table" not in system_narrative


def test_render_changes_instructions_by_detail_level() -> None:
    detailed_request = _request(detail_level=DetailLevel.DETAILED)
    system_detailed, _ = render_estimation_prompt(detailed_request)
    assert "Also list assumptions by phase explicitly." in system_detailed

    summary_request = _request(detail_level=DetailLevel.SUMMARY)
    system_summary, _ = render_estimation_prompt(summary_request)
    assert "Also list assumptions by phase explicitly." not in system_summary
