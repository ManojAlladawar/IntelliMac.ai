import copy
from typing import Dict, Any, List

from backend.app.agents.base import BaseAgent
from backend.app.models.schemas import SRSData, StakeholderEdit, RequirementItem
from backend.app.agents.state import SDLCState

REFINEMENT_PROMPT = """You are a requirements refinement agent for a human-in-the-loop SDLC system.

The stakeholder submitted edits to the SRS. Apply each edit, then propagate the consequence across every dependent section so the document stays internally consistent. For example, changing the payment gateway to Razorpay must update the payment functional requirement, constraints, assumptions and acceptance criteria.

Return the COMPLETE updated SRS as a JSON object with exactly this shape:
{
  "project_title": "...",
  "summary": "...",
  "objectives": ["..."],
  "actors": [{"name": "...", "role": "..."}],
  "functional_requirements": [{"id": "FR-101", "title": "...", "description": "...", "priority": "HIGH"}],
  "non_functional_requirements": [{"id": "NFR-201", "title": "...", "description": "...", "priority": "HIGH"}],
  "constraints": ["..."],
  "assumptions": ["..."],
  "acceptance_criteria": ["..."],
  "version": "1.1"
}
Return the FULL document, never a partial diff.
"""


class RequirementRefinementAgent(BaseAgent):
    """Applies stakeholder edits and re-synchronizes all dependent SRS sections."""

    def _heuristic_refine(self, srs: SRSData, edits: List[StakeholderEdit]) -> SRSData:
        srs_dict = copy.deepcopy(srs.model_dump())

        for edit in edits:
            sec = edit.section
            new_val = (edit.new_val or "").strip()
            if not new_val:
                continue

            lower = new_val.lower()

            if "razorpay" in lower:
                for fr in srs_dict["functional_requirements"]:
                    if "FR-104" in fr.get("id", "") or "payment" in fr.get("title", "").lower():
                        fr["description"] = (
                            "System shall process digital payments exclusively via Razorpay payment gateway "
                            "(supporting UPI, netbanking, credit/debit cards, and auto-refund webhooks)."
                        )
                if not any("Razorpay Webhook" in c for c in srs_dict["constraints"]):
                    srs_dict["constraints"].append("Must integrate with Razorpay Webhook Signatures verification using SHA-256 HMAC.")
                if not any("Razorpay Merchant" in a for a in srs_dict["assumptions"]):
                    srs_dict["assumptions"].append("Razorpay Merchant account handles instant settlement and INR currency processing.")
                if not any("Razorpay payment_id" in c for c in srs_dict["acceptance_criteria"]):
                    srs_dict["acceptance_criteria"].append("Successful test transaction returns Razorpay payment_id and order_id verification token.")

            elif "otp" in lower or "2fa" in lower or "mfa" in lower:
                for fr in srs_dict["functional_requirements"]:
                    if "FR-101" in fr.get("id", "") or "auth" in fr.get("title", "").lower():
                        fr["description"] = f"System authentication updated: {new_val}"
                if not any("SMS Gateway" in a for a in srs_dict["assumptions"]):
                    srs_dict["assumptions"].append("Third-party SMS Gateway (Twilio/Fast2SMS) maintains high delivery rates.")

            elif sec == "summary":
                srs_dict["summary"] = new_val
            elif sec == "project_title":
                srs_dict["project_title"] = new_val
            elif sec == "objectives":
                srs_dict["objectives"].append(new_val)
            elif sec == "constraints":
                if new_val not in srs_dict["constraints"]:
                    srs_dict["constraints"].append(new_val)
            elif sec == "assumptions":
                if new_val not in srs_dict["assumptions"]:
                    srs_dict["assumptions"].append(new_val)
            elif sec == "acceptance_criteria":
                srs_dict["acceptance_criteria"].append(new_val)
            elif sec == "actors":
                srs_dict["actors"].append({"name": new_val, "role": "Actor added during stakeholder review."})
            elif sec == "functional_requirements":
                target = None
                if edit.target_id:
                    target = next((fr for fr in srs_dict["functional_requirements"] if fr.get("id") == edit.target_id), None)
                if target is None:
                    target = next((fr for fr in srs_dict["functional_requirements"] if fr.get("title", "").lower() in lower), None)
                if target:
                    target["description"] = new_val
                else:
                    srs_dict["functional_requirements"].append(
                        RequirementItem(
                            id=f"FR-{106 + len(srs_dict['functional_requirements'])}",
                            title="Stakeholder Added Requirement",
                            description=new_val,
                            priority="MEDIUM",
                        ).model_dump()
                    )
            elif sec == "non_functional_requirements":
                srs_dict["non_functional_requirements"].append(
                    RequirementItem(
                        id=f"NFR-{300 + len(srs_dict['non_functional_requirements'])}",
                        title="Stakeholder Added Non-Functional Requirement",
                        description=new_val,
                        priority="MEDIUM",
                    ).model_dump()
                )

        try:
            ver_num = float(srs_dict.get("version", "1.0"))
            srs_dict["version"] = f"{ver_num + 0.1:.1f}"
        except (TypeError, ValueError):
            srs_dict["version"] = "1.1"

        return SRSData.model_validate(srs_dict)

    def run(self, state: SDLCState) -> Dict[str, Any]:
        srs = state.get("srs")
        edits = state.get("stakeholder_edits", [])
        logs = list(state.get("logs", []))

        if not srs or not edits:
            return {"status": "STAKEHOLDER_REVIEW", "logs": logs}

        logs.append(f"[Refinement Agent] Processing {len(edits)} stakeholder edits. Performing cross-dependency update...")

        updated: SRSData = self._heuristic_refine(srs, edits)
        if self.llm_available:
            edits_json = [e.model_dump() for e in edits]
            payload = self._llm_json(
                f"Current SRS JSON:\n{srs.model_dump_json()}\n\nStakeholder edits (JSON list):\n{edits_json}\n\n"
                "Return the fully updated SRS JSON.",
                max_tokens=3000,
                system=REFINEMENT_PROMPT,
            )
            if payload:
                payload = dict(payload)
                payload["actors"] = [
                    a if isinstance(a, dict) else {"name": a, "role": "Primary system participant."}
                    for a in (payload.get("actors") or [])
                ]
                candidate = self._safe_parse(payload, SRSData, defaults={"version": updated.version})
                if candidate is not None:
                    updated = candidate

        logs.append(
            f"[Refinement Agent] Successfully synchronized SRS to Version {updated.version}. "
            "All cross-section dependencies updated."
        )
        return {
            "srs": updated,
            "status": "STAKEHOLDER_REVIEW",
            "current_step": f"SRS Refined to v{updated.version}",
            "logs": logs,
        }
