import io
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from api import config, database
from api.app import app


@pytest.fixture()
def client(tmp_path, monkeypatch):
    test_db = tmp_path / "test_vericlause.db"
    monkeypatch.setattr(config, "DATABASE_PATH", test_db)
    monkeypatch.setattr(database, "DATABASE_PATH", test_db)
    database.init_db(test_db)
    with TestClient(app) as c:
        yield c


def _register_and_headers(client: TestClient, email: str = "analyst@example.com"):
    resp = client.post(
        "/api/auth/register",
        json={
            "full_name": "Test Analyst",
            "email": email,
            "password": "StrongPassword!123",
            "organization": "Acme Legal",
        },
    )
    assert resp.status_code == 201, resp.text
    token = resp.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


def test_health_and_samples(client: TestClient):
    r = client.get("/api/health")
    assert r.status_code == 200
    body = r.json()
    assert body["status"] == "healthy"
    assert body["app"] == "VeriClause"
    assert "ocr" in body and "nlp" in body

    sr = client.get("/api/samples")
    assert sr.status_code == 200
    assert len(sr.json()["samples"]) >= 3


def test_legacy_extract_endpoint_form_and_validation(client: TestClient):
    bad = client.post("/extract")
    assert bad.status_code == 400

    ok = client.post(
        "/extract",
        data={
            "text": "Agreement made on 12/01/2025 between Alpha Corp and Beta LLC for $250,000. May be terminated with 30 days written notice."
        },
    )
    assert ok.status_code == 200
    data = ok.json()
    assert data["status"] == "success"
    assert "$250,000" in data["entities"]["amounts"]
    assert "12/01/2025" in data["entities"]["dates"]
    assert len(data["entities"]["termination_clause"]) >= 1


def test_auth_isolation_crud_compare_export_analytics(client: TestClient):
    headers_a = _register_and_headers(client, "alice@example.com")
    headers_b = _register_and_headers(client, "bob@example.com")

    # Duplicate email blocked
    dup = client.post(
        "/api/auth/register",
        json={"full_name": "Dup", "email": "alice@example.com", "password": "StrongPassword!123"},
    )
    assert dup.status_code == 409

    # Login succeeds / bad password fails
    bad_login = client.post("/api/auth/login", json={"email": "alice@example.com", "password": "wrong"})
    assert bad_login.status_code == 401
    ok_login = client.post(
        "/api/auth/login", json={"email": "alice@example.com", "password": "StrongPassword!123"}
    )
    assert ok_login.status_code == 200

    # Protected route requires token
    assert client.get("/api/documents").status_code == 401

    msa_text = Path("samples/master_services_agreement.txt").read_text(encoding="utf-8")
    nda_text = Path("samples/nda_agreement.txt").read_text(encoding="utf-8")

    doc1_resp = client.post(
        "/api/documents/analyze-text",
        json={"title": "Apex MSA", "text": msa_text, "save_to_vault": True},
        headers=headers_a,
    )
    assert doc1_resp.status_code == 201
    doc1 = doc1_resp.json()["document"]

    doc2_resp = client.post(
        "/api/documents/upload",
        files={"file": ("nda.txt", io.BytesIO(nda_text.encode("utf-8")), "text/plain")},
        data={"title": "Meridian NDA"},
        headers=headers_a,
    )
    assert doc2_resp.status_code == 201
    doc2 = doc2_resp.json()["document"]

    # User B cannot read User A's document
    assert client.get(f"/api/documents/{doc1['id']}", headers=headers_b).status_code == 404

    # Search & filter
    listed = client.get("/api/documents?search=Apex", headers=headers_a)
    assert listed.status_code == 200
    assert listed.json()["total"] == 1

    # Update notes & status
    patched = client.patch(
        f"/api/documents/{doc1['id']}",
        json={"status": "approved", "notes": "Reviewed liability cap with counsel."},
        headers=headers_a,
    )
    assert patched.status_code == 200
    assert patched.json()["document"]["status"] == "approved"
    assert "liability cap" in patched.json()["document"]["notes"]

    # Compare
    cmp_resp = client.post(
        "/api/documents/compare",
        json={"document_a_id": doc1["id"], "document_b_id": doc2["id"]},
        headers=headers_a,
    )
    assert cmp_resp.status_code == 200
    assert "risk_delta" in cmp_resp.json()
    assert "diff" in cmp_resp.json()

    # Exports
    for fmt in ("json", "csv", "md"):
        exp = client.get(f"/api/documents/{doc1['id']}/export?format={fmt}", headers=headers_a)
        assert exp.status_code == 200
        assert len(exp.text) > 40

    # Analytics
    analytics = client.get("/api/analytics/summary", headers=headers_a)
    assert analytics.status_code == 200
    assert analytics.json()["total_documents"] == 2
    assert analytics.json()["total_clauses_detected"] > 0

    # Invalid file upload rejected
    bad_file = client.post(
        "/api/documents/upload",
        files={"file": ("malware.exe", io.BytesIO(b"MZ12345"), "application/octet-stream")},
        headers=headers_a,
    )
    assert bad_file.status_code == 400

    # Delete
    deleted = client.delete(f"/api/documents/{doc2['id']}", headers=headers_a)
    assert deleted.status_code == 200
    assert client.get(f"/api/documents/{doc2['id']}", headers=headers_a).status_code == 404
