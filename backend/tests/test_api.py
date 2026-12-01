"""
backend/tests/test_api.py
-------------------------
End-to-end FastAPI test suite using TestClient and an isolated SQLite test database.
Covers authentication, authorization, data isolation, symptom analysis, emergency triage,
PDF report upload & extraction, combined assessment, chatbot, and file deletion.
"""

import io
import os
import sys
from pathlib import Path

import pymupdf
import pytest
from fastapi.testclient import TestClient

PROJECT_ROOT = Path(__file__).resolve().parents[2]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

TEST_DB_PATH = PROJECT_ROOT / "backend" / "tests" / "test_healthcare.db"
if TEST_DB_PATH.exists():
    TEST_DB_PATH.unlink()
os.environ["DATABASE_URL"] = f"sqlite:///{TEST_DB_PATH.as_posix()}"

from backend.main import app  # noqa: E402

client = TestClient(app)


def _make_sample_cbc_pdf_bytes() -> bytes:
    """Create a real in-memory PDF containing CBC laboratory values."""
    doc = pymupdf.open()
    page = doc.new_page()
    page.insert_text(
        (72, 72),
        (
            "City Diagnostic Laboratory - Complete Blood Count (CBC)\n"
            "Hemoglobin: 10.8 g/dL (12.0 - 15.5) L\n"
            "WBC: 7500 /uL (4000 - 11000)\n"
            "Platelet Count: 250000 /uL (150000 - 450000)\n"
            "Fasting Blood Glucose: 132 mg/dL (70 - 99) H\n"
        ),
    )
    pdf_bytes = doc.tobytes()
    doc.close()
    return pdf_bytes


@pytest.fixture(scope="module")
def auth_tokens():
    """Register two distinct users to test auth, features, and data isolation."""
    resp_a = client.post(
        "/api/auth/register",
        json={
            "full_name": "Aarav Sharma",
            "email": "aarav@example.com",
            "age": 24,
            "gender": "Male",
            "password": "StrongPassword123",
            "confirm_password": "StrongPassword123",
            "consent_accepted": True,
        },
    )
    assert resp_a.status_code == 201, resp_a.text
    token_a = resp_a.json()["access_token"]

    resp_b = client.post(
        "/api/auth/register",
        json={
            "full_name": "Priya Nair",
            "email": "priya@example.com",
            "age": 26,
            "gender": "Female",
            "password": "StrongPassword456",
            "confirm_password": "StrongPassword456",
            "consent_accepted": True,
        },
    )
    assert resp_b.status_code == 201, resp_b.text
    token_b = resp_b.json()["access_token"]

    return {"a": token_a, "b": token_b}


def test_health_endpoint():
    r = client.get("/api/health")
    assert r.status_code == 200
    assert r.json()["status"] == "ok"


def test_registration_requires_consent_and_blocks_duplicate():
    no_consent = client.post(
        "/api/auth/register",
        json={
            "full_name": "No Consent",
            "email": "noconsent@example.com",
            "age": 22,
            "password": "StrongPassword123",
            "confirm_password": "StrongPassword123",
            "consent_accepted": False,
        },
    )
    assert no_consent.status_code == 422

    # Duplicate email using dedicated address
    dup1 = client.post(
        "/api/auth/register",
        json={
            "full_name": "Dup User",
            "email": "dup_check@example.com",
            "age": 22,
            "password": "StrongPassword123",
            "confirm_password": "StrongPassword123",
            "consent_accepted": True,
        },
    )
    assert dup1.status_code == 201
    dup2 = client.post(
        "/api/auth/register",
        json={
            "full_name": "Dup User",
            "email": "dup_check@example.com",
            "age": 22,
            "password": "StrongPassword123",
            "confirm_password": "StrongPassword123",
            "consent_accepted": True,
        },
    )
    assert dup2.status_code == 409


def test_unauthorized_access_blocked():
    r = client.get("/api/dashboard/summary")
    assert r.status_code == 401


def test_login_and_me(auth_tokens):
    login = client.post(
        "/api/auth/login",
        json={"email": "aarav@example.com", "password": "StrongPassword123"},
    )
    assert login.status_code == 200
    token = login.json()["access_token"]

    me = client.get("/api/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert me.status_code == 200
    assert me.json()["user"]["email"] == "aarav@example.com"


def test_symptom_analysis_and_emergency_triage(auth_tokens):
    headers = {"Authorization": f"Bearer {auth_tokens['a']}"}

    # Normal symptom submission
    res = client.post(
        "/api/symptoms/analyze",
        headers=headers,
        json={
            "main_symptom": "Fever",
            "additional_symptoms": ["cough", "fatigue", "body_pain"],
            "duration": "1-3 days",
            "severity": "Moderate",
        },
    )
    assert res.status_code == 200, res.text
    data = res.json()
    assert data["emergency_alert"]["is_emergency"] is False
    assert len(data["assessment"]["associations"]) == 3

    # Emergency red-flag submission
    em_res = client.post(
        "/api/symptoms/analyze",
        headers=headers,
        json={
            "main_symptom": "Severe Chest Pain",
            "additional_symptoms": ["breathing_difficulty"],
            "duration": "Less than 24 hours",
            "severity": "Severe",
        },
    )
    assert em_res.status_code == 200
    em_data = em_res.json()
    assert em_data["emergency_alert"]["is_emergency"] is True
    assert "112" in em_data["emergency_alert"]["warning_message"]
    assert em_data["assessment"]["associations"] == []


def test_pdf_upload_extraction_isolation_and_deletion(auth_tokens):
    headers_a = {"Authorization": f"Bearer {auth_tokens['a']}"}
    headers_b = {"Authorization": f"Bearer {auth_tokens['b']}"}

    # Invalid file extension rejected
    bad = client.post(
        "/api/reports/upload",
        headers=headers_a,
        files={"file": ("malware.exe", b"MZ...", "application/octet-stream")},
        data={"report_category": "CBC"},
    )
    assert bad.status_code == 400

    # Valid PDF upload
    pdf_bytes = _make_sample_cbc_pdf_bytes()
    up = client.post(
        "/api/reports/upload",
        headers=headers_a,
        files={"file": ("cbc_report.pdf", io.BytesIO(pdf_bytes), "application/pdf")},
        data={"report_category": "Complete Blood Count (CBC)"},
    )
    assert up.status_code == 201, up.text
    report = up.json()["report"]
    report_id = report["id"]
    assert len(report["lab_values"]) >= 3

    # User B cannot view User A's report
    iso = client.get(f"/api/reports/{report_id}", headers=headers_b)
    assert iso.status_code == 404

    # Combined assessment works
    comb = client.post(
        "/api/assessment/combined",
        headers=headers_a,
        json={"medical_report_id": report_id, "main_symptom": "Fatigue"},
    )
    assert comb.status_code == 200
    assert "combined_assessment" in comb.json()

    # Delete report
    dele = client.delete(f"/api/reports/{report_id}", headers=headers_a)
    assert dele.status_code == 200


def test_chatbot_and_emergency_detection(auth_tokens):
    headers = {"Authorization": f"Bearer {auth_tokens['a']}"}

    r1 = client.post(
        "/api/chat/message",
        headers=headers,
        json={"message": "What does Hemoglobin mean?", "include_context": True, "consent_confirmed": True},
    )
    assert r1.status_code == 200
    assert "oxygen" in r1.json()["reply"]["message"].lower()

    r2 = client.post(
        "/api/chat/message",
        headers=headers,
        json={"message": "I have severe chest pain and cannot breathe", "include_context": False, "consent_confirmed": True},
    )
    assert r2.status_code == 200
    assert r2.json()["reply"]["is_emergency"] is True


def test_ml_performance_endpoint(auth_tokens):
    headers = {"Authorization": f"Bearer {auth_tokens['a']}"}
    r = client.get("/api/ml/performance", headers=headers)
    assert r.status_code == 200
    ev = r.json()["evaluation"]
    assert ev["accuracy"] > 80
    assert "Synthetic" in ev["dataset_provenance"]
