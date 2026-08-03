from typing import List, Dict, Any, Optional
from pydantic import BaseModel, Field

class ClarificationQuestion(BaseModel):
    id: str
    question: str
    category: str  # e.g., "Actors", "Authentication", "Integrations", "Security"
    suggested_answer: str
    user_answer: Optional[str] = None

class RequirementItem(BaseModel):
    id: str
    title: str
    description: str
    priority: str = "HIGH"  # HIGH, MEDIUM, LOW

class SRSData(BaseModel):
    project_title: str
    summary: str
    objectives: List[str]
    actors: List[Dict[str, str]]  # name, role/description
    functional_requirements: List[RequirementItem]
    non_functional_requirements: List[RequirementItem]
    constraints: List[str]
    assumptions: List[str]
    acceptance_criteria: List[str]
    version: str = "1.0"

class StakeholderEdit(BaseModel):
    section: str  # e.g. "functional_requirements", "actors", "constraints"
    target_id: Optional[str] = None
    old_val: Optional[str] = None
    new_val: str
    refinement_reason: str = "Stakeholder custom business rule update"

class DevTask(BaseModel):
    id: str
    title: str
    category: str  # Backend, Frontend, Database, API, Testing
    description: str
    dependencies: List[str] = []
    status: str = "PENDING"  # PENDING, IN_PROGRESS, COMPLETED

class GeneratedArtifacts(BaseModel):
    backend_code: Dict[str, str] = {}  # filename -> code
    frontend_code: Dict[str, str] = {}  # filename -> code
    db_schema: Dict[str, str] = {}      # filename -> SQL/schema
    api_specs: Dict[str, str] = {}       # filename -> OpenAPI/Swagger
    testing_code: Dict[str, str] = {}   # filename -> tests
    architecture_diagram: str = ""      # Mermaid diagram markdown

class RAGGuideline(BaseModel):
    id: str
    category: str  # Coding Standards, Architecture, Security, Database, API
    title: str
    content: str
    applied_rules: List[str]

class ProjectCreateRequest(BaseModel):
    idea: str
    company_name: str = "Enterprise Org"

class ClarificationsSubmitRequest(BaseModel):
    answers: Dict[str, str]  # question_id -> user answer string

class StakeholderEditRequest(BaseModel):
    edits: List[StakeholderEdit]
