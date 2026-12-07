"""End-to-end backend integration tests for InterviewGenius AI."""

import os
import tempfile
import pytest
from fastapi.testclient import TestClient

os.environ["AI_MODE"] = "mock"
os.environ["DATABASE_URL"] = f"sqlite:///{os.path.join(tempfile.gettempdir(), 'ig_test.db')}"

from app.main import app  # noqa: E402
from database.session import Base, engine  # noqa: E402


@pytest.fixture(scope="module", autouse=True)
def setup_database():
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    yield
    Base.metadata.drop_all(bind=engine)


client = TestClient(app)


def _register_and_login(email: str = "alex@example.com"):
    res = client.post(
        "/auth/register",
        json={"full_name": "Alex Rivera", "email": email, "password": "Password123!"},
    )
    assert res.status_code == 201, res.text
    data = res.json()
    return data["access_token"], {"Authorization": f"Bearer {data['access_token']}"}


def test_health_check():
    res = client.get("/health")
    assert res.status_code == 200
    assert res.json()["status"] == "healthy"


def test_auth_profile_and_password_reset():
    token, headers = _register_and_login("auth@example.com")

    # Duplicate email fails
    dup = client.post(
        "/auth/register",
        json={"full_name": "Alex", "email": "auth@example.com", "password": "Password123!"},
    )
    assert dup.status_code == 400

    # Profile update
    prof = client.put(
        "/profile",
        headers=headers,
        json={"preferred_job_role": "Backend Engineer", "technical_skills": ["Python", "FastAPI", "PostgreSQL"]},
    )
    assert prof.status_code == 200
    assert prof.json()["profile"]["preferred_job_role"] == "Backend Engineer"

    # Forgot + reset password
    fp = client.post("/auth/forgot-password", json={"email": "auth@example.com"})
    assert fp.status_code == 200
    reset_tok = fp.json().get("dev_reset_token")
    assert reset_tok

    rp = client.post("/auth/reset-password", json={"token": reset_tok, "new_password": "NewPassword456!"})
    assert rp.status_code == 200

    login_new = client.post("/auth/login", json={"email": "auth@example.com", "password": "NewPassword456!"})
    assert login_new.status_code == 200


def test_resume_and_job_matching():
    _, headers = _register_and_login("resume@example.com")

    sample_resume = b"Alex Rivera\nalex@example.com\nB.Tech Computer Science\nSkills: Python, FastAPI, SQL, Docker, React\nProject: Built a real-time chat app."
    up = client.post(
        "/resume/upload",
        headers=headers,
        files={"file": ("resume.txt", sample_resume, "text/plain")},
    )
    assert up.status_code == 200, up.text
    resume_id = up.json()["id"]
    assert "Python" in up.json()["extracted_data"]["technical_skills"]

    jd = client.post(
        "/job/analyze",
        headers=headers,
        json={
            "title": "Senior Python Engineer",
            "company": "Acme Corp",
            "raw_text": "We need 3+ years of Python, FastAPI, PostgreSQL, Redis, Docker, and Kubernetes experience to build scalable APIs.",
        },
    )
    assert jd.status_code == 200, jd.text
    jd_id = jd.json()["id"]
    assert "match_percentage" in jd.json()["match_report"]

    re_analyze = client.post("/resume/analyze", headers=headers, json={"resume_id": resume_id, "job_description_id": jd_id})
    assert re_analyze.status_code == 200


def test_full_interview_rest_and_pdf_report():
    _, headers = _register_and_login("interview@example.com")

    create = client.post(
        "/interview/create",
        headers=headers,
        json={
            "job_role": "Full Stack Engineer",
            "experience_level": "Mid-Level",
            "category": "Technical interview",
            "difficulty": "medium",
            "duration_minutes": 20,
            "mode": "text",
            "language": "English",
            "copilot_enabled": True,
        },
    )
    assert create.status_code == 200
    iv_id = create.json()["id"]

    start = client.post("/interview/start", headers=headers, json={"interview_id": iv_id})
    assert start.status_code == 200
    q1_id = start.json()["question"]["id"]

    ans1 = client.post(
        "/interview/answer",
        headers=headers,
        json={
            "interview_id": iv_id,
            "question_id": q1_id,
            "answer_text": "I built a distributed FastAPI and Next.js platform using PostgreSQL and Redis caching, reducing p95 latency by 40 percent.",
            "duration_seconds": 35.0,
        },
    )
    assert ans1.status_code == 200
    assert ans1.json()["evaluation"]["score"] > 0

    q2 = client.post("/interview/next-question", headers=headers, json={"interview_id": iv_id})
    assert q2.status_code == 200
    assert q2.json()["order_index"] == 2

    end = client.post("/interview/end", headers=headers, json={"interview_id": iv_id})
    assert end.status_code == 200
    assert end.json()["status"] == "completed"

    pdf = client.get(f"/analytics/report?interview_id={iv_id}&format=pdf", headers=headers)
    assert pdf.status_code == 200
    assert pdf.headers["content-type"] == "application/pdf"
    assert pdf.content.startswith(b"%PDF")


def test_websocket_interview_flow():
    token, headers = _register_and_login("ws@example.com")
    create = client.post(
        "/interview/create",
        headers=headers,
        json={"job_role": "Software Engineer", "category": "Behavioral interview", "copilot_enabled": True},
    )
    iv_id = create.json()["id"]

    with client.websocket_connect(f"/ws/interview/{iv_id}?token={token}") as ws:
        conn = ws.receive_json()
        assert conn["type"] == "connected"

        ws.send_json({"type": "start"})
        q_msg = ws.receive_json()
        assert q_msg["type"] == "question"
        q_id = q_msg["question"]["id"]

        ws.send_json({"type": "transcript_partial", "question_id": q_id, "text": "In my last internship I led the API migration"})
        ack = ws.receive_json()
        assert ack["type"] == "transcript_ack"
        hints = ws.receive_json()
        assert hints["type"] == "copilot_hints"

        ws.send_json({
            "type": "submit_answer",
            "question_id": q_id,
            "answer_text": "Situation: Our API had high latency. Task: Reduce response time. Action: Added Redis caching. Result: Cut latency by 50%.",
            "duration_seconds": 25.0,
            "auto_next": False,
        })
        assert ws.receive_json()["type"] == "status"
        ev = ws.receive_json()
        assert ev["type"] == "evaluation"

        ws.send_json({"type": "end"})
        done = ws.receive_json()
        assert done["type"] == "completed"


def test_coding_sandbox_and_security():
    _, headers = _register_and_login("coding@example.com")

    gen = client.post("/coding/generate", headers=headers, json={"difficulty": "easy", "topic": "Arrays", "language": "python"})
    assert gen.status_code == 200
    problem = gen.json()

    # Run valid starter code
    exe = client.post(
        "/coding/execute",
        headers=headers,
        json={
            "language": "python",
            "source_code": problem["starter_code"],
            "test_cases": problem["sample_test_cases"],
        },
    )
    assert exe.status_code == 200
    assert exe.json()["passed_tests"] == len(problem["sample_test_cases"])

    # Blocked unsafe code
    blocked = client.post(
        "/coding/execute",
        headers=headers,
        json={
            "language": "python",
            "source_code": "import os\nprint(os.listdir('.'))",
            "test_cases": [],
        },
    )
    assert blocked.status_code == 200
    assert blocked.json()["status"] == "blocked"


def test_star_learning_and_dashboard():
    _, headers = _register_and_login("coach@example.com")

    star = client.post(
        "/star-builder",
        headers=headers,
        json={
            "question_prompt": "Tell me about a time you resolved a conflict.",
            "incomplete_answer": "We disagreed on database choice so I ran a benchmark and we picked Postgres.",
            "save_answer": True,
        },
    )
    assert star.status_code == 200
    assert "structured_answer" in star.json()

    roadmap = client.post("/learning/roadmap", headers=headers, json={"target_role": "Backend Engineer"})
    assert roadmap.status_code == 200
    assert "weekly_plan" in roadmap.json()

    dash = client.get("/analytics/dashboard", headers=headers)
    assert dash.status_code == 200
    assert "readiness_score" in dash.json()
