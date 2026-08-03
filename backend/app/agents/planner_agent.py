from typing import Dict, Any, List

from backend.app.agents.base import BaseAgent
from backend.app.models.schemas import DevTask
from backend.app.agents.state import SDLCState

PLANNING_PROMPT = """You are a development planning agent. Decompose an approved Software Requirements Specification (SRS) into a concrete engineering task breakdown.

Return a JSON object:
{
  "tasks": [
    {
      "id": "TSK-01",
      "title": "Concise task title",
      "category": "Backend | Frontend | Database | API | Testing",
      "description": "Concrete engineering deliverable",
      "dependencies": ["TSK-XX"],
      "status": "PENDING"
    }
  ]
}

Rules:
- Cover Backend, Database, API, Frontend and Testing categories.
- Dependencies must reference task ids that appear earlier in the list.
- Each task must be actionable by a specialized engineer.
"""


class DevelopmentPlanningAgent(BaseAgent):
    """Decomposes an approved SRS into discrete engineering tasks."""

    def _heuristic_tasks(self, state: SDLCState) -> List[DevTask]:
        srs = state.get("srs")
        proj_text = ""
        if srs:
            proj_text = f"{srs.project_title} {srs.summary} {srs.model_dump_json()}".lower()

        def t(title: str, category: str, description: str, deps: List[str], idx: int) -> DevTask:
            return DevTask(
                id=f"TSK-{idx:02d}",
                title=title,
                category=category,
                description=description,
                dependencies=deps,
                status="PENDING",
            )

        has_payments = any(k in proj_text for k in ["payment", "checkout", "razorpay", "stripe", "gateway", "order", "cart"])
        has_tracking = any(k in proj_text for k in ["track", "delivery", "real-time", "notification", "live"])
        has_admin = any(k in proj_text for k in ["admin", "dashboard", "report", "analytics", "manage"])

        tasks = [
            t(
                "Authentication & Authorization Core",
                "Backend",
                "Implement JWT authentication, RBAC middleware, password hashing, and user session management.",
                [],
                1,
            ),
            t(
                "Domain Entity Relational Model & Migrations",
                "Database",
                "Design PostgreSQL tables for domain entities with UUID primary keys, audit timestamps, and foreign key constraints.",
                ["TSK-01"],
                2,
            ),
            t(
                "RESTful Resource APIs",
                "API",
                "Expose versioned REST endpoints with pagination, standardized error payloads, and OpenAPI documentation.",
                ["TSK-02"],
                3,
            ),
        ]

        if has_payments:
            tasks.append(
                t(
                    "Payment Gateway Integration",
                    "Backend",
                    "Integrate payment gateway with webhook verification, idempotent handlers, and settlement ledger updates.",
                    ["TSK-03"],
                    4,
                )
            )
            next_idx = 5
        else:
            next_idx = 4

        if has_tracking:
            tasks.append(
                t(
                    "Real-Time Event & Notification Service",
                    "Backend",
                    "Implement WebSocket/SSE live status broadcasting and event-driven notification pipelines.",
                    ["TSK-03"],
                    next_idx,
                )
            )
            next_idx += 1

        tasks.append(
            t(
                "Responsive Web Dashboard",
                "Frontend",
                "Build the single-page React dashboard consuming the REST APIs with role-aware views and live updates.",
                ["TSK-03"],
                next_idx,
            )
        )
        next_idx += 1

        if has_admin:
            tasks.append(
                t(
                    "Admin Console & Reporting",
                    "Frontend",
                    "Implement admin views for user management, operational metrics, and audit reporting.",
                    [f"TSK-{next_idx - 1:02d}"],
                    next_idx,
                )
            )
            next_idx += 1

        deps_for_tests = [t.id for t in tasks if t.category == "Backend"]
        tasks.append(
            t(
                "Automated Test Suite",
                "Testing",
                "Write PyTest unit and integration tests covering auth, business logic, API endpoints, and mocked external services.",
                deps_for_tests,
                next_idx,
            )
        )
        return tasks

    def run(self, state: SDLCState) -> Dict[str, Any]:
        logs = list(state.get("logs", []))
        logs.append("[Development Planner Agent] Decomposing approved SRS into engineering tasks...")

        tasks: List[DevTask] = self._heuristic_tasks(state)
        if self.llm_available:
            srs_json = state["srs"].model_dump_json() if state.get("srs") else "{}"
            payload = self._llm_json(
                f"Approved SRS JSON:\n{srs_json}\n\nReturn the task decomposition JSON.",
                max_tokens=2500,
                system=PLANNING_PROMPT,
            )
            parsed = self._parse_list(payload, "tasks", DevTask)
            if parsed:
                tasks = parsed

        logs.append(f"[Development Planner Agent] Decomposed SRS into {len(tasks)} actionable engineering tasks.")
        return {
            "tasks": tasks,
            "status": "PLANNING_TASKS",
            "current_step": f"Task Decomposition Complete ({len(tasks)} tasks)",
            "logs": logs,
        }
