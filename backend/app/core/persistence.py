import json
import threading
from typing import Any, Optional

from backend.app.core.paths import PROJECTS_DIR, ensure_data_dirs
from backend.app.models.schemas import (
    ClarificationQuestion,
    DevTask,
    GeneratedArtifacts,
    RAGGuideline,
    SRSData,
    StakeholderEdit,
)


def encode_state(state: dict) -> dict:
    """Convert a state dict (with pydantic model values) to a JSON-safe dict."""
    encoded: dict = {}
    for key, value in state.items():
        if isinstance(value, list):
            encoded[key] = [
                item.model_dump() if hasattr(item, "model_dump") else item for item in value
            ]
        elif isinstance(value, dict):
            encoded[key] = {k: v.model_dump() if hasattr(v, "model_dump") else v for k, v in value.items()}
        elif hasattr(value, "model_dump"):
            encoded[key] = value.model_dump()
        else:
            encoded[key] = value
    return encoded


def decode_state(data: dict) -> dict:
    """Rebuild a state dict with proper pydantic models from stored JSON."""
    if not data:
        return {}

    def _revive(items: list, model) -> list:
        return [model.model_validate(item) if isinstance(item, dict) else item for item in items]

    state = dict(data)
    if "clarifications" in state and state["clarifications"]:
        state["clarifications"] = _revive(state["clarifications"], ClarificationQuestion)
    if "srs" in state and state["srs"]:
        state["srs"] = SRSData.model_validate(state["srs"])
    if "stakeholder_edits" in state and state["stakeholder_edits"]:
        state["stakeholder_edits"] = _revive(state["stakeholder_edits"], StakeholderEdit)
    if "tasks" in state and state["tasks"]:
        state["tasks"] = _revive(state["tasks"], DevTask)
    if "artifacts" in state and state["artifacts"]:
        state["artifacts"] = GeneratedArtifacts.model_validate(state["artifacts"])
    if "rag_guidelines" in state and state["rag_guidelines"]:
        state["rag_guidelines"] = _revive(state["rag_guidelines"], RAGGuideline)
    return state


class ProjectStore:
    """
    JSON-file-backed project persistence. Each project is stored as its own
    JSON file under ``data/projects`` so it survives server restarts.
    """

    def __init__(self, directory: Optional[str] = None) -> None:
        self.dir = directory or str(PROJECTS_DIR)
        self._lock = threading.RLock()
        ensure_data_dirs()

    def _path(self, project_id: str):
        return f"{self.dir}/{project_id}.json"

    def save(self, project_id: str, state: dict) -> None:
        with self._lock:
            path = self._path(project_id)
            with open(path, "w", encoding="utf-8") as fh:
                json.dump(encode_state(state), fh, indent=2, default=str)

    def load(self, project_id: str) -> Optional[dict]:
        with self._lock:
            path = self._path(project_id)
            try:
                with open(path, "r", encoding="utf-8") as fh:
                    return decode_state(json.load(fh))
            except FileNotFoundError:
                return None
            except (json.JSONDecodeError, ValueError):
                return None

    def delete(self, project_id: str) -> bool:
        with self._lock:
            path = self._path(project_id)
            try:
                import os
                os.remove(path)
                return True
            except FileNotFoundError:
                return False

    def list_projects(self) -> list[str]:
        import os
        with self._lock:
            if not os.path.isdir(self.dir):
                return []
            return sorted(
                f[:-5]
                for f in os.listdir(self.dir)
                if f.endswith(".json")
            )


project_store = ProjectStore()
