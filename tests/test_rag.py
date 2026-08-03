from backend.app.models.schemas import RAGGuideline
from backend.app.rag.vector_store import rag_store


def test_retrieve_returns_requested_k():
    docs = rag_store.retrieve("fastapi oauth jwt bearer tokens", top_k=3)
    assert len(docs) == 3


def test_retrieve_ranks_security_guideline_first_for_auth_query():
    docs = rag_store.retrieve("authentication jwt password hashing security", top_k=5)
    assert docs[0].id == "RAG-001"


def test_retrieve_ranks_database_guideline_for_schema_query():
    docs = rag_store.retrieve("postgresql table schema primary keys index", top_k=5)
    assert docs[0].id == "RAG-002"


def test_add_guideline_appears_in_get_all():
    g = RAGGuideline(
        id="RAG-TEST",
        category="Testing",
        title="Test Guideline",
        content="Content",
        applied_rules=["Rule"],
    )
    rag_store.add_guideline(g)
    assert any(d.id == "RAG-TEST" for d in rag_store.get_all())
