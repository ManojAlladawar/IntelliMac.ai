import io
import zipfile


def _create(client, idea="Build an online food delivery app where users can order food."):
    res = client.post("/api/projects", json={"idea": idea, "company_name": "Test Co"})
    assert res.status_code == 200
    return res.json()


def _clarify(client, pid, data):
    answers = {q["id"]: q["suggested_answer"] for q in data["clarifications"]}
    res = client.post(f"/api/projects/{pid}/clarify", json={"answers": answers})
    assert res.status_code == 200
    return res.json()


def _run_full_pipeline(client):
    data = _create(client)
    pid = data["project_id"]
    data = _clarify(client, pid, data)
    assert data["status"] == "STAKEHOLDER_REVIEW"
    assert data["srs"]["version"] == "1.0"

    res = client.post(
        f"/api/projects/{pid}/refine",
        json={"edits": [{"section": "functional_requirements", "new_val": "Razorpay payment gateway"}]},
    )
    assert res.status_code == 200
    assert res.json()["srs"]["version"] == "1.1"

    res = client.post(f"/api/projects/{pid}/approve")
    assert res.status_code == 200
    data = res.json()
    assert data["status"] == "COMPLETED"
    assert data["tasks"]
    assert data["artifacts"]["backend_code"]
    return data


def test_full_pipeline(client):
    data = _run_full_pipeline(client)
    assert data["artifacts"]["db_schema"]
    assert data["artifacts"]["frontend_code"]
    assert data["artifacts"]["testing_code"]
    assert data["artifacts"]["architecture_diagram"]


def test_approve_without_srs_returns_409(client):
    data = _create(client)
    res = client.post(f"/api/projects/{data['project_id']}/approve")
    assert res.status_code == 409


def test_refine_without_srs_returns_409(client):
    data = _create(client)
    res = client.post(
        f"/api/projects/{data['project_id']}/refine",
        json={"edits": [{"section": "x", "new_val": "y"}]},
    )
    assert res.status_code == 409


def test_refine_with_empty_edits_returns_422(client):
    data = _create(client)
    res = client.post(f"/api/projects/{data['project_id']}/refine", json={"edits": []})
    assert res.status_code == 422


def test_unknown_project_returns_404(client):
    assert client.get("/api/projects/00000000").status_code == 404
    assert client.post("/api/projects/00000000/approve").status_code == 404


def test_export_returns_repo_zip(client):
    data = _run_full_pipeline(client)
    pid = data["project_id"]
    res = client.get(f"/api/projects/{pid}/export")
    assert res.status_code == 200
    assert res.headers["content-type"] == "application/zip"

    zf = zipfile.ZipFile(io.BytesIO(res.content))
    names = zf.namelist()
    assert "backend/main.py" in names
    assert "database/schema.sql" in names
    assert "testing/test_main.py" in names
    assert "README.md" in names


def test_export_without_artifacts_returns_409(client):
    data = _create(client)
    assert client.get(f"/api/projects/{data['project_id']}/export").status_code == 409


def test_list_and_delete(client):
    data = _create(client)
    pid = data["project_id"]
    listing = client.get("/api/projects").json()
    assert any(p["project_id"] == pid for p in listing)

    res = client.delete(f"/api/projects/{pid}")
    assert res.status_code == 200
    assert client.get(f"/api/projects/{pid}").status_code == 404


def test_rag_guidelines_endpoints(client):
    assert client.get("/api/rag/guidelines").status_code == 200
    res = client.post(
        "/api/rag/guidelines",
        json={
            "id": "RAG-NEW",
            "category": "Security",
            "title": "New Policy",
            "content": "Content",
            "applied_rules": ["Rule"],
        },
    )
    assert res.status_code == 200
    assert any(g["id"] == "RAG-NEW" for g in client.get("/api/rag/guidelines").json())


def test_system_status_endpoint(client):
    res = client.get("/api/status")
    assert res.status_code == 200
    data = res.json()
    assert data["service"] == "IntelliMac.ai SDLC Automation Platform"
    assert data["llm_provider"] in {"local-engine", "groq", "openai", "gemini"}
    assert data["rag_guidelines"] >= 1
    assert data["active_projects"] >= 0
