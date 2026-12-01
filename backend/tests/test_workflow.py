"""System tests covering the full teacher and student workflows plus security rules."""
from tests.conftest import register_and_login

DOCX = ("notes.docx", None, "application/vnd.openxmlformats-officedocument.wordprocessingml.document")


def _teacher_flow(client, docx_bytes):
    th, teacher = register_and_login(client, "Tara Teacher", "tara@example.com", "teacher")
    up = client.post("/api/documents/upload", headers=th, files={"file": ("notes.docx", docx_bytes, DOCX[2])})
    assert up.status_code == 201, up.text
    doc = up.json()
    assert doc["status"] == "processed" and doc["topics"]
    gen = client.post("/api/questions/generate", headers=th, json={"document_id": doc["id"], "num_questions": 6})
    assert gen.status_code == 201, gen.text
    questions = gen.json()
    assert len(questions) >= 3
    for q in questions:
        assert len(q["options"]) == 4 and sum(o["is_correct"] for o in q["options"]) == 1
        assert client.post(f"/api/questions/{q['id']}/approve", headers=th).status_code == 200
    return th, teacher, doc, questions


def test_full_workflow(client, docx_bytes):
    th, teacher, doc, questions = _teacher_flow(client, docx_bytes)
    sh, student = register_and_login(client, "Sam Student", "sam@example.com", "student")

    a = client.post("/api/assessments", headers=th, json={
        "title": "Biology Quiz", "question_ids": [q["id"] for q in questions], "duration_minutes": 20,
        "marks_per_question": 2,
    })
    assert a.status_code == 201, a.text
    aid = a.json()["id"]
    assert client.get("/api/auth/students", headers=th).json()[0]["id"] == student["id"]
    assert client.post(f"/api/assessments/{aid}/assign", headers=th, json={"student_ids": [student["id"]]}).status_code == 200

    # student sees assignment; answer key must not leak
    listing = client.get("/api/assessments", headers=sh).json()
    assert listing[0]["status"] == "assigned"
    detail = client.get(f"/api/assessments/{aid}", headers=sh).json()
    assert all("is_correct" not in o for q in detail["questions"] for o in q["options"])

    # answer first half correctly, rest wrongly
    by_id = {q["id"]: q for q in questions}
    responses = []
    for i, q in enumerate(detail["questions"]):
        full = by_id[q["id"]]
        correct = next(o["id"] for o in full["options"] if o["is_correct"])
        wrong = next(o["id"] for o in full["options"] if not o["is_correct"])
        responses.append({"question_id": q["id"], "selected_option_id": correct if i % 2 == 0 else wrong})
    res = client.post(f"/api/assessments/{aid}/submit", headers=sh, json={"responses": responses})
    assert res.status_code == 200, res.text
    result = res.json()
    n_correct = sum(1 for i in range(len(responses)) if i % 2 == 0)
    assert result["score"] == n_correct * 2
    assert result["total_marks"] == len(responses) * 2
    assert result["topic_breakdown"]

    # double submission blocked
    assert client.post(f"/api/assessments/{aid}/submit", headers=sh, json={"responses": responses}).status_code == 409

    # results, performance, learning
    assert client.get(f"/api/results/{result['attempt_id']}", headers=sh).status_code == 200
    perf = client.get(f"/api/performance/{student['id']}", headers=sh).json()
    assert perf["topics"] and perf["average_percentage"] == result["percentage"]
    assert client.get("/api/learning/weak-topics", headers=sh).status_code == 200
    recs = client.get("/api/learning/recommendations", headers=sh).json()
    assert recs and all(r["message"] for r in recs)

    # analytics
    t_over = client.get("/api/analytics/overview", headers=th).json()
    assert t_over["attempts"] == 1 and t_over["assessments"] == 1
    assert client.get("/api/analytics/topics", headers=th).json()
    assert client.get("/api/analytics/assessments", headers=th).json()["assessments"][0]["attempts"] == 1
    s_over = client.get("/api/analytics/overview", headers=sh).json()
    assert s_over["completed"] == 1


def test_auth_rules(client):
    register_and_login(client, "A Teacher", "a@example.com", "teacher")
    dup = client.post("/api/auth/register", json={"full_name": "A Teacher", "email": "a@example.com",
                                                  "password": "password123", "role": "teacher"})
    assert dup.status_code == 409 and dup.json()["success"] is False
    bad = client.post("/api/auth/login", json={"email": "a@example.com", "password": "wrong-password"})
    assert bad.status_code == 401
    assert client.get("/api/auth/me").status_code == 401
    short = client.post("/api/auth/register", json={"full_name": "Bob", "email": "b@example.com", "password": "123", "role": "student"})
    assert short.status_code == 422 and short.json()["error"]["code"] == "VALIDATION_ERROR"


def test_role_and_ownership_enforcement(client, docx_bytes):
    th, _, doc, questions = _teacher_flow(client, docx_bytes)
    sh, student = register_and_login(client, "Stu", "stu@example.com", "student")
    other_th, _ = register_and_login(client, "Other", "other@example.com", "teacher")
    # students cannot upload / generate / create assessments
    assert client.post("/api/documents/upload", headers=sh, files={"file": ("n.docx", docx_bytes, DOCX[2])}).status_code == 403
    assert client.post("/api/assessments", headers=sh, json={"title": "x", "question_ids": [questions[0]["id"]]}).status_code == 403
    # another teacher cannot see this teacher's document
    assert client.get(f"/api/documents/{doc['id']}", headers=other_th).status_code == 404
    # a student cannot view another student's performance
    _, other_student = register_and_login(client, "Stu2", "stu2@example.com", "student")
    assert client.get(f"/api/performance/{other_student['id']}", headers=sh).status_code == 403
    # unassigned assessment is forbidden for the student
    a = client.post("/api/assessments", headers=th, json={"title": "Quiz", "question_ids": [questions[0]["id"]]}).json()
    assert client.get(f"/api/assessments/{a['id']}", headers=sh).status_code == 403


def test_document_validation(client):
    th, _ = register_and_login(client, "Tom", "t@example.com", "teacher")
    assert client.post("/api/documents/upload", headers=th, files={"file": ("a.txt", b"hello", "text/plain")}).status_code == 415
    assert client.post("/api/documents/upload", headers=th, files={"file": ("a.pdf", b"", "application/pdf")}).status_code == 400
    bad = client.post("/api/documents/upload", headers=th, files={"file": ("a.pdf", b"not a real pdf", "application/pdf")})
    assert bad.status_code == 201 and bad.json()["status"] == "failed"


def test_question_edit_and_unapproved_blocked(client, docx_bytes):
    th, _, doc, questions = _teacher_flow(client, docx_bytes)
    q = questions[0]
    new_opts = [{"text": f"Option {i}", "is_correct": i == 2} for i in range(4)]
    upd = client.put(f"/api/questions/{q['id']}", headers=th, json={"text": "Edited question text here?", "options": new_opts})
    assert upd.status_code == 200 and upd.json()["options"][2]["is_correct"] is True
    bad = client.put(f"/api/questions/{q['id']}", headers=th, json={"options": new_opts[:3]})
    assert bad.status_code == 422
    client.post(f"/api/questions/{q['id']}/reject", headers=th)
    res = client.post("/api/assessments", headers=th, json={"title": "Quiz", "question_ids": [q["id"]]})
    assert res.status_code == 422


def test_granite_response_parsing():
    import pytest
    from modules.question_generation.granite_client import parse_questions
    from shared.utilities.errors import AppError

    raw = 'Here you go: [{"question": "What is the capital of France?", "options": ["Paris","Rome","Berlin","Madrid"], "correct_index": 0, "explanation": "Paris.", "difficulty": "easy"}, {"question": "bad", "options": ["a"], "correct_index": 9}]'
    parsed = parse_questions(raw)
    assert len(parsed) == 1 and parsed[0].correct_index == 0
    with pytest.raises(AppError):
        parse_questions("no json here")


def test_adaptive_difficulty():
    from modules.learning_engine.service import adaptive_difficulty

    assert adaptive_difficulty(90, "medium") == "hard"
    assert adaptive_difficulty(40, "medium") == "easy"
    assert adaptive_difficulty(70, "medium") == "medium"
    assert adaptive_difficulty(95, "hard") == "hard"
    assert adaptive_difficulty(10, "easy") == "easy"
