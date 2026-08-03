from typing import List, Dict, Any, Optional, TypedDict
from backend.app.models.schemas import (
    ClarificationQuestion, SRSData, StakeholderEdit, DevTask, GeneratedArtifacts, RAGGuideline
)

class SDLCState(TypedDict):
    project_id: str
    idea: str
    company_name: str
    status: str  # ANALYZING, AWAITING_CLARIFICATION, GENERATING_SRS, STAKEHOLDER_REVIEW, REFINING_SRS, APPROVED, PLANNING_TASKS, GENERATING_CODE, COMPLETED
    clarifications: List[ClarificationQuestion]
    srs: Optional[SRSData]
    stakeholder_edits: List[StakeholderEdit]
    approval_status: str  # PENDING, APPROVED, REJECTED
    tasks: List[DevTask]
    artifacts: Optional[GeneratedArtifacts]
    rag_guidelines: List[RAGGuideline]
    logs: List[str]
    current_step: str
    created_at: str
    updated_at: str
