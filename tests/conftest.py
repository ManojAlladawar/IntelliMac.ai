import os
import tempfile

# Force deterministic (non-LLM) agent paths for the whole test session, and
# isolate persistence into a throwaway directory BEFORE any app module imports.
os.environ["LLM_ENABLED"] = "0"
os.environ["INTELLIMAC_DATA_DIR"] = tempfile.mkdtemp(prefix="intellimac_test_")

import pytest
from fastapi.testclient import TestClient

from backend.app.main import app, PROJECT_DB, PROJECT_SUBSCRIBERS
from backend.app.core.persistence import project_store
from backend.app.rag import vector_store


@pytest.fixture(scope="session")
def client():
    with TestClient(app) as c:
        yield c


@pytest.fixture(autouse=True)
def clean_state():
    PROJECT_DB.clear()
    PROJECT_SUBSCRIBERS.clear()
    for pid in project_store.list_projects():
        project_store.delete(pid)
    vector_store.rag_store.documents = list(vector_store.ENTERPRISE_KNOWLEDGE_BASE)
    yield
