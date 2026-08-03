from typing import Dict, Any, List

from backend.app.agents.base import BaseAgent
from backend.app.models.schemas import ClarificationQuestion
from backend.app.agents.state import SDLCState

CLARIFICATION_PROMPT = """You are a senior requirements analyst agent. Given a raw natural-language software idea, dig into the genuine ambiguities a stakeholder must resolve before a formal SRS can be compiled. Every question must be tailored to THIS idea — never generic boilerplate.

Return a JSON object with exactly this shape:
{
  "clarifications": [
    {
      "id": "Q1",
      "question": "Concise clarifying question about a specific ambiguity in the idea",
      "category": "one of: Actors & Roles | Authentication & Security | Integrations | Data & Persistence | Performance & Scale | Notifications & Real-time | Reporting & Analytics | Compliance | Deployment & Infra",
      "suggested_answer": "A realistic, domain-specific default answer"
    }
  ]
}

Rules:
- Ask 8-10 clarifying questions.
- Required coverage — map each to the most relevant ambiguity in THIS idea:
  1. Actors & user roles
  2. Authentication & security
  3. Third-party integrations / external systems
  4. Data storage & core domain entities
  5. Performance, scale & SLA
  6. Notifications, real-time or messaging needs (if the idea implies any)
  7. Reporting, analytics or admin needs (if the idea implies any)
  8. Compliance, regulatory or privacy constraints (if the idea implies any)
  9. Deployment / infrastructure target
  10. One more domain-specific ambiguity unique to the idea
- Suggested answers must be concrete and specific to the domain (e.g. for a clinic: "HIPAA-compliant patient records with auditable access logs"), never empty.
- Only ask what is genuinely ambiguous; infer the rest.
"""


class RequirementAnalystAgent(BaseAgent):
    """Analyzes an idea and produces domain-specific clarification questions."""

    # ------------------------------------------------------------------ #
    # Deterministic fallback (used when no LLM is configured)
    # ------------------------------------------------------------------ #
    def _heuristic_questions(self, idea: str) -> List[ClarificationQuestion]:
        idea_lower = idea.lower()

        has_payments = any(
            k in idea_lower
            for k in ["payment", "order", "money", "transfer", "buy", "cart", "checkout", "stripe", "razorpay", "billing", "bank", "subscription"]
        )
        has_tracking = any(
            k in idea_lower
            for k in ["track", "map", "gps", "location", "real-time", "live", "notification", "notify", "websocket", "delivery", "status update"]
        )
        has_admin = any(
            k in idea_lower
            for k in ["admin", "manage", "teller", "dashboard", "report", "analytics", "analytics", "oversight", "monitor"]
        )
        has_data = any(
            k in idea_lower
            for k in ["data", "record", "storage", "catalog", "inventory", "document", "profile", "database"]
        )

        is_food = "food" in idea_lower or "delivery" in idea_lower or "restaurant" in idea_lower
        is_bank = "bank" in idea_lower or "finance" in idea_lower or "trading" in idea_lower
        is_shop = "ecommerce" in idea_lower or "store" in idea_lower or "shop" in idea_lower or "marketplace" in idea_lower
        is_health = "health" in idea_lower or "doctor" in idea_lower or "clinic" in idea_lower or "hospital" in idea_lower or "patient" in idea_lower

        actors_suggestion = "End Customers, Business Partners, Operational Staff, and System Admin"
        if is_food:
            actors_suggestion = "Customers, Restaurant Owners, Delivery Drivers, and Platform Admin"
        elif is_bank:
            actors_suggestion = "Account Holders, Branch Tellers, Compliance Auditors, and System Admin"
        elif is_shop:
            actors_suggestion = "Shoppers, Merchant Sellers, Inventory Managers, and Platform Admin"
        elif is_health:
            actors_suggestion = "Patients, Healthcare Providers / Doctors, Pharmacists, and Hospital Admin"

        auth_suggestion = "OAuth2 JWT Bearer tokens with Role-Based Access Control (RBAC) and bcrypt password hashing"
        if is_bank:
            auth_suggestion = "2FA TOTP Authentication, biometric OTP verification, and immutable audit logging"
        elif is_health:
            auth_suggestion = "Role-based access (patients/doctors/staff) with HIPAA-compliant session control and audit logs"
        elif "mobile" in idea_lower or is_food:
            auth_suggestion = "Mobile SMS OTP + Google / Apple OAuth2 single sign-on with RBAC"

        storage_suggestion = "PostgreSQL with UUID primary keys, JSONB for flexible domain data, and Redis for caching"
        if is_food:
            storage_suggestion = "PostgreSQL for users, restaurants, menu_items, orders, order_items, and payments; Redis for cart and live delivery-tracking state"
        elif is_bank:
            storage_suggestion = "PostgreSQL with strict ACID transactional integrity, encrypted columns for PII/credentials, and Redis for rate limiting"
        elif is_shop:
            storage_suggestion = "PostgreSQL for products, inventory, carts and orders; Redis for hot-product caching and session state"
        elif is_health:
            storage_suggestion = "PostgreSQL for patient records, appointments and prescriptions with field-level encryption and full audit trails"

        notification_suggestion = "Transactional email (SendGrid) + SMS (Twilio) for critical events, and WebSocket/SSE for live in-app updates"
        if has_tracking:
            notification_suggestion = "Real-time WebSocket/SSE status push, push/SMS notifications to end users, and email digests for operational staff"

        reporting_suggestion = "Role-based admin dashboard with key metrics, scheduled CSV/Excel exports, and a drill-down analytics view"

        deployment_suggestion = "Dockerized services on a cloud Kubernetes cluster with a CI/CD pipeline, Prometheus/Grafana monitoring, and automatic TLS"

        questions: List[ClarificationQuestion] = [
            ClarificationQuestion(
                id="Q1",
                question="Who are the primary domain actors and operational user roles required for this system?",
                category="Actors & Roles",
                suggested_answer=actors_suggestion,
                user_answer=None,
            ),
            ClarificationQuestion(
                id="Q2",
                question="What authentication and multi-factor security standard is mandated?",
                category="Authentication & Security",
                suggested_answer=auth_suggestion,
                user_answer=None,
            ),
        ]

        if has_payments:
            questions.append(
                ClarificationQuestion(
                    id="Q3",
                    question="Which payment processors or financial gateways must be supported, and which currencies?",
                    category="Integrations",
                    suggested_answer="Razorpay, Stripe Webhooks, and Direct Bank Transfer (ACH/UPI) in INR and USD",
                    user_answer=None,
                )
            )
        else:
            questions.append(
                ClarificationQuestion(
                    id="Q3",
                    question="Which external 3rd-party APIs, CRM systems, or messaging gateways must the system integrate with?",
                    category="Integrations",
                    suggested_answer="SendGrid Email API, Twilio SMS, and event-driven Pub/Sub via Redis",
                    user_answer=None,
                )
            )

        questions.append(
            ClarificationQuestion(
                id="Q4",
                question="What are the peak operational SLA performance and availability requirements?",
                category="Performance & Scale",
                suggested_answer="99.9% uptime SLA with p99 API latency below 250ms and support for 10x traffic bursts",
                user_answer=None,
            )
        )

        if has_data or is_bank or is_health:
            questions.append(
                ClarificationQuestion(
                    id="Q5",
                    question="How should core domain data be stored, structured, and secured at rest?",
                    category="Data & Persistence",
                    suggested_answer=storage_suggestion,
                    user_answer=None,
                )
            )
        else:
            questions.append(
                ClarificationQuestion(
                    id="Q5",
                    question="What core entities must the system model and persist, and how should they be stored?",
                    category="Data & Persistence",
                    suggested_answer=storage_suggestion,
                    user_answer=None,
                )
            )

        if has_tracking:
            questions.append(
                ClarificationQuestion(
                    id="Q6",
                    question="What notifications and real-time behavior are required (live tracking, alerts, push)?",
                    category="Notifications & Real-time",
                    suggested_answer=notification_suggestion,
                    user_answer=None,
                )
            )
        else:
            questions.append(
                ClarificationQuestion(
                    id="Q6",
                    question="Which notification channels (email, SMS, in-app, push) must the system support for user communication?",
                    category="Notifications & Real-time",
                    suggested_answer=notification_suggestion,
                    user_answer=None,
                )
            )

        if has_admin:
            questions.append(
                ClarificationQuestion(
                    id="Q7",
                    question="What reporting, analytics, and admin oversight capabilities are required?",
                    category="Reporting & Analytics",
                    suggested_answer=reporting_suggestion,
                    user_answer=None,
                )
            )

        if is_bank or is_health:
            questions.append(
                ClarificationQuestion(
                    id="Q8",
                    question="Which regulatory or compliance frameworks must the system comply with (e.g. HIPAA, PCI-DSS, SOC2)?",
                    category="Compliance",
                    suggested_answer=("HIPAA-compliant patient data handling with audit logging" if is_health
                                      else "PCI-DSS Level 1 for card data with 2FA and full transaction audit trails"),
                    user_answer=None,
                )
            )
        else:
            questions.append(
                ClarificationQuestion(
                    id="Q8",
                    question="Which data-privacy and compliance constraints apply (e.g. GDPR, local data residency)?",
                    category="Compliance",
                    suggested_answer="GDPR-compliant data handling with consent management and data-residency controls",
                    user_answer=None,
                )
            )

        questions.append(
            ClarificationQuestion(
                id="Q9",
                question="What deployment and infrastructure target is expected for production?",
                category="Deployment & Infra",
                suggested_answer=deployment_suggestion,
                user_answer=None,
            )
        )

        # One domain-specific question unique to the idea.
        if is_health:
            domain_q = ("How should appointment scheduling and doctor availability be managed "
                        "(slots, rescheduling, reminders)?")
            domain_default = "Fixed time-slot scheduling with auto-reminders, cancellation windows, and waitlist"
        elif is_food:
            domain_q = "How should order lifecycle and delivery assignment work (zones, batching, live tracking)?"
            domain_default = "Zone-based order dispatch, automated driver assignment, and live status timeline"
        elif is_bank:
            domain_q = "What transaction limits, approval workflows, and fraud checks must be enforced?"
            domain_default = "Configurable per-tier limits, dual-approval for large transfers, and rule-based fraud screening"
        elif is_shop:
            domain_q = "How should inventory, pricing, and promotions be managed across sellers?"
            domain_default = "Central catalog with per-seller inventory, discount codes, and automatic low-stock alerts"
        else:
            domain_q = "Which domain-specific workflow or business rule is most critical for the MVP?"
            domain_default = "Core happy-path workflow first, with edge cases handled in later iterations"

        questions.append(
            ClarificationQuestion(
                id="Q10",
                question=domain_q,
                category="Domain Specific",
                suggested_answer=domain_default,
                user_answer=None,
            )
        )
        return questions

    # ------------------------------------------------------------------ #
    def run(self, state: SDLCState) -> Dict[str, Any]:
        # Idempotency guard: the graph re-enters this node when resuming after a
        # human gate (clarify / refine / approve). Existing questions & answers
        # must be preserved untouched.
        if state.get("clarifications"):
            return {}

        idea = state["idea"].strip()
        logs = list(state.get("logs", []))
        logs.append(f"[Requirement Analyst Agent] Starting deep domain analysis for: '{idea}'")

        clarifications: List[ClarificationQuestion] = []

        payload = self._llm_json(
            f"Software idea: \"{idea}\"\n\nProduce the 8-10 domain-tailored clarification questions as JSON.",
            max_tokens=1600,
            system=CLARIFICATION_PROMPT,
        )
        parsed = self._parse_list(
            payload, "clarifications", ClarificationQuestion, alt_keys=("clarificationQuestions", "questions")
        )
        if parsed:
            clarifications = parsed
        else:
            clarifications = self._heuristic_questions(idea)

        logs.append(f"[Requirement Analyst Agent] Identified {len(clarifications)} domain clarification requirements.")
        return {
            "clarifications": clarifications,
            "status": "AWAITING_CLARIFICATION",
            "current_step": "Requirement Analysis Complete - Clarification Loop Active",
            "logs": logs,
        }
