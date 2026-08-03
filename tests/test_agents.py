from backend.app.agents.requirement_analyst import RequirementAnalystAgent
from backend.app.agents.srs_generator import SRSGeneratorAgent
from backend.app.agents.refinement_agent import RequirementRefinementAgent
from backend.app.agents.planner_agent import DevelopmentPlanningAgent
from backend.app.agents.dev_agents import DevelopmentAgentsOrchestrator
from backend.app.models.schemas import StakeholderEdit


def base_state(idea="Build an online food delivery app where users can order food."):
    return {
        "project_id": "t1",
        "idea": idea,
        "company_name": "Test Co",
        "status": "ANALYZING",
        "clarifications": [],
        "srs": None,
        "stakeholder_edits": [],
        "approval_status": "PENDING",
        "tasks": [],
        "artifacts": None,
        "rag_guidelines": [],
        "logs": [],
        "current_step": "",
        "created_at": "2026-01-01T00:00:00+00:00",
        "updated_at": "2026-01-01T00:00:00+00:00",
    }


def test_analyst_generates_clarifications():
    out = RequirementAnalystAgent().run(base_state())
    assert len(out["clarifications"]) >= 6
    assert all(q.id and q.question and q.suggested_answer for q in out["clarifications"])
    assert out["status"] == "AWAITING_CLARIFICATION"


def test_analyst_questions_cover_distinct_categories():
    out = RequirementAnalystAgent().run(base_state())
    categories = {q.category for q in out["clarifications"]}
    assert len(categories) >= 6
    assert "Actors & Roles" in categories
    assert "Authentication & Security" in categories
    assert "Data & Persistence" in categories
    assert "Deployment & Infra" in categories


def test_analyst_is_idempotent_for_graph_resume():
    state = base_state()
    first = RequirementAnalystAgent().run(state)
    state.update(first)
    # Second run (as the graph resumes) must not regenerate or duplicate logs.
    out = RequirementAnalystAgent().run(state)
    assert out == {}


def _completed_srs_state():
    state = base_state()
    analyst_out = RequirementAnalystAgent().run(state)
    state.update(analyst_out)
    for q in state["clarifications"]:
        q.user_answer = q.suggested_answer
    srs_out = SRSGeneratorAgent().run(state)
    state.update(srs_out)
    return state


def test_srs_generator_builds_valid_srs():
    state = _completed_srs_state()
    srs = state["srs"]
    assert srs.version == "1.0"
    assert len(srs.functional_requirements) >= 5
    assert len(srs.actors) >= 3
    assert srs.project_title


def test_refinement_bumps_version_and_propagates_razorpay():
    state = _completed_srs_state()
    state["stakeholder_edits"] = [
        StakeholderEdit(section="functional_requirements", new_val="Use Razorpay payment gateway")
    ]
    out = RequirementRefinementAgent().run(state)
    srs = out["srs"]
    assert srs.version == "1.1"
    assert any("Razorpay" in c for c in srs.constraints)


def test_refinement_dedupes_on_repeated_edit():
    state = _completed_srs_state()
    edit = StakeholderEdit(section="assumptions", new_val="Assume cloud deployment")
    state["stakeholder_edits"] = [edit]
    out1 = RequirementRefinementAgent().run(state)

    # Second refine operates on the already-refined SRS (as in the API flow).
    state["srs"] = out1["srs"]
    state["stakeholder_edits"] = [edit]
    out2 = RequirementRefinementAgent().run(state)
    assert out1["srs"].version == "1.1"
    assert out2["srs"].version == "1.2"
    assert out1["srs"].assumptions.count("Assume cloud deployment") == 1


def test_planner_covers_all_categories():
    state = _completed_srs_state()
    out = DevelopmentPlanningAgent().run(state)
    categories = {t.category for t in out["tasks"]}
    assert {"Backend", "Frontend", "Database", "API", "Testing"} <= categories
    assert len(out["tasks"]) >= 5


def test_dev_agents_generate_all_artifact_types():
    state = _completed_srs_state()
    state["tasks"] = DevelopmentPlanningAgent().run(state)["tasks"]
    out = DevelopmentAgentsOrchestrator().run(state)
    artifacts = out["artifacts"]
    assert artifacts.backend_code
    assert artifacts.db_schema
    assert artifacts.api_specs
    assert artifacts.frontend_code
    assert artifacts.testing_code
    assert artifacts.architecture_diagram
    assert out["status"] == "COMPLETED"
    assert out["rag_guidelines"]
