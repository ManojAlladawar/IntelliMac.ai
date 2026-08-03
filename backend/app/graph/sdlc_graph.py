from typing import Dict, Any, Literal

from langgraph.graph import StateGraph, END

from backend.app.agents.state import SDLCState
from backend.app.agents.requirement_analyst import RequirementAnalystAgent
from backend.app.agents.srs_generator import SRSGeneratorAgent
from backend.app.agents.refinement_agent import RequirementRefinementAgent
from backend.app.agents.planner_agent import DevelopmentPlanningAgent
from backend.app.agents.dev_agents import DevelopmentAgentsOrchestrator

analyst_agent = RequirementAnalystAgent()
srs_agent = SRSGeneratorAgent()
refinement_agent = RequirementRefinementAgent()
planner_agent = DevelopmentPlanningAgent()
dev_agents = DevelopmentAgentsOrchestrator()


def node_requirement_analysis(state: SDLCState) -> Dict[str, Any]:
    return analyst_agent.run(state)


def node_srs_generation(state: SDLCState) -> Dict[str, Any]:
    return srs_agent.run(state)


def node_srs_refinement(state: SDLCState) -> Dict[str, Any]:
    return refinement_agent.run(state)


def node_development_planning(state: SDLCState) -> Dict[str, Any]:
    return planner_agent.run(state)


def node_code_generation(state: SDLCState) -> Dict[str, Any]:
    return dev_agents.run(state)


def router_after_analysis(state: SDLCState) -> Literal["generate_srs", "refine_srs", "plan_tasks", END]:
    """
    Resume router.

    The graph is invoked once per user action with the current project state as
    input. The router inspects the state to decide which stage resumes:

    - approval granted          -> jump straight to development planning + code gen
    - pending stakeholder edits -> run the refinement agent
    - unanswered clarifications -> pause for the human-in-the-loop gate
    - otherwise                 -> compile the SRS from answered clarifications
    """
    if state.get("approval_status") == "APPROVED":
        return "plan_tasks"
    if state.get("stakeholder_edits"):
        return "refine_srs"
    unanswered = [q for q in state.get("clarifications", []) if q.user_answer is None]
    if unanswered:
        return END
    return "generate_srs"


workflow = StateGraph(SDLCState)

workflow.add_node("analyze", node_requirement_analysis)
workflow.add_node("generate_srs", node_srs_generation)
workflow.add_node("refine_srs", node_srs_refinement)
workflow.add_node("plan_tasks", node_development_planning)
workflow.add_node("generate_code", node_code_generation)

workflow.set_entry_point("analyze")
workflow.add_conditional_edges("analyze", router_after_analysis)

workflow.add_edge("generate_srs", END)  # Stakeholder review gate
workflow.add_edge("refine_srs", END)    # Returns to stakeholder review gate
workflow.add_edge("plan_tasks", "generate_code")
workflow.add_edge("generate_code", END)

sdlc_app = workflow.compile()
