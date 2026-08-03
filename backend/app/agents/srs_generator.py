import re
from typing import Dict, Any, List

from backend.app.agents.base import BaseAgent
from backend.app.models.schemas import SRSData, RequirementItem
from backend.app.agents.state import SDLCState

SRS_PROMPT = """You are a software requirements engineer. Produce a complete, coherent Software Requirements Specification (SRS) as a JSON object.

JSON shape (all fields required):
{
  "project_title": "Short Product Name",
  "summary": "2-3 sentence executive summary",
  "objectives": ["objective 1", "objective 2", "objective 3"],
  "actors": [{"name": "Actor Name", "role": "description of the actor's role"}],
  "functional_requirements": [
    {"id": "FR-101", "title": "Short title", "description": "testable 'The system shall ...' statement", "priority": "HIGH"}
  ],
  "non_functional_requirements": [
    {"id": "NFR-201", "title": "Short title", "description": "quality attribute requirement", "priority": "HIGH"}
  ],
  "constraints": ["technical constraint"],
  "assumptions": ["assumption"],
  "acceptance_criteria": ["verifiable acceptance criterion"]
}

Rules:
- Every functional requirement must be a testable "The system shall ..." statement.
- Faithfully reflect ALL answered clarification questions: actors, auth/security, integrations,
  data persistence, performance/SLA, notifications, reporting, compliance, deployment, and the
  domain-specific workflow.
- Include 8-12 functional requirements and at least 5 non-functional requirements.
- Acceptance criteria must be objectively verifiable.
"""


class SRSGeneratorAgent(BaseAgent):
    """Compiles a structured SRS document from the idea + answered clarifications."""

    def _heuristic_srs(self, state: SDLCState) -> SRSData:
        idea = state["idea"].strip()
        clarifications = state.get("clarifications", [])
        q_map = {q.id: (q.user_answer if q.user_answer else q.suggested_answer) for q in clarifications}

        clean_idea = re.sub(r"^(i want|build|create|make|design)\s+(an?|a)\s+", "", idea, flags=re.IGNORECASE)
        title_words = clean_idea.split()[:5]
        project_title = f"{' '.join(title_words).title()} Platform"

        summary = (
            f"Enterprise-grade software platform engineered for: {idea}. Incorporates automated business logic, "
            f"role-based governance ({q_map.get('Q1', 'multi-actor')}), secure access control "
            f"({q_map.get('Q2', 'OAuth2 JWT')}), external integrations ({q_map.get('Q3', 'REST services')}), "
            f"and robust persistence ({q_map.get('Q5', 'PostgreSQL')})."
        )

        actors_raw = q_map.get("Q1", "End Users, Operators, Admin")
        actor_names = [a.strip() for a in actors_raw.split(",") if a.strip()]
        actors = []
        for name in actor_names:
            role_desc = f"Main system participant responsible for {name.lower()} operations."
            if "admin" in name.lower():
                role_desc = "Platform administrator overseeing system configurations, security policies, and audit logs."
            elif any(k in name.lower() for k in ["customer", "user", "client", "patient", "shopper"]):
                role_desc = "Primary end-user initiating transactions, managing profile, and viewing live status."
            actors.append({"name": name, "role": role_desc})

        func_reqs = [
            RequirementItem(
                id="FR-101",
                title="Identity & Access Governance",
                description=f"System shall enforce secure authentication using {q_map.get('Q2', 'OAuth2 JWT Bearer Tokens')} with role-based authorization.",
                priority="HIGH",
            ),
            RequirementItem(
                id="FR-102",
                title="Core Domain Processing Engine",
                description=f"System shall automate the primary workflow activities: {idea}.",
                priority="HIGH",
            ),
            RequirementItem(
                id="FR-103",
                title="External Gateway & Service Integration",
                description=f"System shall integrate with external services via {q_map.get('Q3', 'REST Webhooks and Payment APIs')}.",
                priority="HIGH",
            ),
            RequirementItem(
                id="FR-104",
                title="Transaction Settlement & Payment Processing",
                description="System shall process transactions, track ledger state, and issue automated status events.",
                priority="HIGH",
            ),
            RequirementItem(
                id="FR-105",
                title="Real-Time Notifications & Live Updates",
                description=f"System shall push notifications and live status updates: {q_map.get('Q6', 'email, SMS, and in-app events')}.",
                priority="MEDIUM",
            ),
            RequirementItem(
                id="FR-106",
                title="Domain Data Persistence & Integrity",
                description=f"System shall persist domain entities reliably using {q_map.get('Q5', 'PostgreSQL with JSONB and Redis caching')}, enforcing referential integrity.",
                priority="HIGH",
            ),
        ]

        if q_map.get("Q7"):
            func_reqs.append(
                RequirementItem(
                    id="FR-107",
                    title="Reporting & Analytics Dashboard",
                    description=f"System shall provide role-based reporting and analytics: {q_map.get('Q7')}.",
                    priority="MEDIUM",
                )
            )

        if q_map.get("Q10"):
            func_reqs.append(
                RequirementItem(
                    id="FR-108",
                    title="Domain-Specific Business Workflow",
                    description=f"System shall enforce the critical domain workflow: {q_map.get('Q10')}.",
                    priority="HIGH",
                )
            )

        non_func_reqs = [
            RequirementItem(
                id="NFR-201",
                title="Operational Latency & Performance",
                description=f"System shall adhere to SLA requirements: {q_map.get('Q4', 'Sub-250ms API latency with 99.9% availability')}.",
                priority="HIGH",
            ),
            RequirementItem(
                id="NFR-202",
                title="Horizontal Elastic Scalability",
                description="Architecture shall support horizontal autoscaling to handle 10x traffic bursts without performance degradation.",
                priority="HIGH",
            ),
            RequirementItem(
                id="NFR-203",
                title="Zero-Trust Security & Encryption",
                description="All sensitive fields at rest must be encrypted (AES-256) and in transit (TLS 1.3).",
                priority="HIGH",
            ),
            RequirementItem(
                id="NFR-204",
                title="Compliance & Auditability",
                description=f"System shall comply with {q_map.get('Q8', 'GDPR-equivalent data-privacy requirements')} and keep immutable audit logs of sensitive actions.",
                priority="MEDIUM",
            ),
            RequirementItem(
                id="NFR-205",
                title="Deployment & Observability",
                description=f"System shall deploy as containerized services with monitoring as per: {q_map.get('Q9', 'Kubernetes with Prometheus/Grafana')}.",
                priority="MEDIUM",
            ),
        ]

        return SRSData(
            project_title=project_title,
            summary=summary,
            objectives=[
                f"Reduce operational processing overhead for {project_title}.",
                "Enforce strict data integrity and zero-trust security controls.",
                "Deliver sub-second interactive user experiences across web and mobile endpoints.",
            ],
            actors=actors,
            functional_requirements=func_reqs,
            non_functional_requirements=non_func_reqs,
            constraints=[
                "Must comply with enterprise security auditing and regulatory standards.",
                "All API dependencies must provide fallback circuit-breaker mechanisms.",
            ],
            assumptions=[
                "Infrastructure deployed in containerized cloud environment (Kubernetes / Docker).",
                "Third-party external APIs maintain guaranteed 99.9% uptime SLAs.",
            ],
            acceptance_criteria=[
                "100% of defined functional requirements validated through automated integration tests.",
                "Load testing verifies sub-250ms p99 latency under max concurrent load.",
            ],
            version="1.0",
        )

    def _coerce_actors(self, actors: Any) -> List[Dict[str, str]]:
        coerced: List[Dict[str, str]] = []
        if not isinstance(actors, list):
            return coerced
        for actor in actors:
            if isinstance(actor, str):
                coerced.append({"name": actor, "role": "Primary system participant."})
            elif isinstance(actor, dict):
                name = actor.get("name") or actor.get("role") or "Participant"
                role = actor.get("role") or actor.get("description") or "Primary system participant."
                coerced.append({"name": str(name), "role": str(role)})
        return coerced

    def run(self, state: SDLCState) -> Dict[str, Any]:
        idea = state["idea"].strip()
        clarifications = state.get("clarifications", [])
        logs = list(state.get("logs", []))
        logs.append("[Requirement Generation Agent] Compiling structured SRS Document (v1.0)...")

        qa_lines = "\n".join(
            f"- {q.id} [{q.category}]: {q.user_answer or q.suggested_answer}" for q in clarifications
        )

        srs: SRSData = self._heuristic_srs(state)
        if self.llm_available:
            payload = self._llm_json(
                f"Product idea: \"{idea}\"\n\nClarified requirements:\n{qa_lines or '(none provided)'}\n\nReturn the SRS JSON.",
                max_tokens=4000,
                system=SRS_PROMPT,
            )
            if payload:
                payload = dict(payload)
                payload["actors"] = self._coerce_actors(payload.get("actors"))
                candidate = self._safe_parse(payload, SRSData, defaults={"version": "1.0"})
                if candidate is not None:
                    srs = candidate

        logs.append(
            f"[Requirement Generation Agent] Successfully compiled SRS v{srs.version} "
            f"({len(srs.functional_requirements)} Functional Requirements, {len(srs.actors)} Actors)."
        )

        return {
            "srs": srs,
            "status": "STAKEHOLDER_REVIEW",
            "current_step": "SRS v1.0 Compiled - Ready for Stakeholder Review",
            "logs": logs,
        }
