"""Інтеграційний тест повного сценарію навчання через REST API."""


def auth(client, email, password, name="Користувач", role="student", register=True):
    if register:
        r = client.post("/api/auth/register", json={"email": email, "password": password, "full_name": name, "role": role})
        assert r.status_code == 201, r.text
    r = client.post("/api/auth/login", json={"email": email, "password": password})
    return {"Authorization": f"Bearer {r.json()['access_token']}"}


def test_full_learning_flow(client):
    teacher = auth(client, "t@edu.ua", "teacher1", "Викладач", "teacher")
    student = auth(client, "s@edu.ua", "student1", "Студент")

    # адміністратора створюємо напряму через фабрику
    from app.core.database import Database
    from app.models import Category
    db = Database().session()
    db.add(Category(name="Програмування", slug="programming"))
    db.commit()

    spec = {
        "title": "Тестовий курс", "category_id": 1, "price": 1000, "publish": True,
        "modules": [{"title": "Модуль 1", "lessons": [
            {"kind": "text", "title": "Теорія", "content": "Матеріал уроку"},
            {"kind": "quiz", "title": "Тест", "questions": [
                {"text": "2+2?", "qtype": "single", "options": [{"text": "4", "is_correct": True}, {"text": "5"}]},
                {"text": "Назва патерну?", "qtype": "text", "correct_text": "facade"},
            ]},
        ]}],
    }
    r = client.post("/api/teacher/courses", json=spec, headers=teacher)
    assert r.status_code == 201, r.text
    course = r.json()
    lessons = course["modules"][0]["lessons"]

    assert client.get(f"/api/lessons/{lessons[0]['id']}", headers=student).status_code == 403  # Proxy

    r = client.post(f"/api/courses/{course['id']}/enroll", json={}, headers=student)
    assert r.status_code == 201 and r.json()["price_paid"] == 1000

    assert client.post(f"/api/lessons/{lessons[0]['id']}/complete", headers=student).json()["progress"] == 50.0

    quiz = client.get(f"/api/lessons/{lessons[1]['id']}", headers=student).json()
    assert "is_correct" not in str(quiz["questions"])  # відповіді не розкриваються
    q1, q2 = quiz["questions"]
    answers = {str(q1["id"]): q1["options"][0]["id"], str(q2["id"]): "Facade"}
    result = client.post(f"/api/lessons/{lessons[1]['id']}/quiz", json={"answers": answers}, headers=student).json()
    assert result["passed"] and result["progress"]["course_completed"]

    certs = client.get("/api/me/certificates", headers=student).json()
    assert len(certs) == 1 and certs[0]["final_score"] == 100.0
    assert client.get(f"/api/certificates/{certs[0]['number']}").status_code == 200

    notes = client.get("/api/notifications", headers=student).json()["items"]
    assert any("Сертифікат" in n["title"] for n in notes)  # Observer


def test_text_answer_goes_to_teacher_review(client):
    teacher = auth(client, "t2@edu.ua", "teacher1", "Викладач", "teacher")
    student = auth(client, "s2@edu.ua", "student1", "Студент")
    from app.core.database import Database
    from app.models import Category
    db = Database().session()
    db.add(Category(name="Дизайн", slug="design"))
    db.commit()
    spec = {"title": "Курс 2", "category_id": 1, "publish": True, "modules": [{"title": "M", "lessons": [
        {"kind": "quiz", "title": "Q", "questions": [{"text": "Що таке UX?", "qtype": "text", "correct_text": "user experience"}]}]}]}
    course = client.post("/api/teacher/courses", json=spec, headers=teacher).json()
    quiz_id = course["modules"][0]["lessons"][0]["id"]
    client.post(f"/api/courses/{course['id']}/enroll", json={}, headers=student)
    q = client.get(f"/api/lessons/{quiz_id}", headers=student).json()["questions"][0]
    r = client.post(f"/api/lessons/{quiz_id}/quiz", json={"answers": {str(q["id"]): "досвід користувача"}}, headers=student).json()
    assert r["status"] == "pending_review" and not r["passed"]

    pending = client.get("/api/teacher/attempts/pending", headers=teacher).json()
    assert len(pending) == 1
    reviewed = client.post(f"/api/teacher/attempts/{pending[0]['id']}/review",
                           json={"points": {str(q["id"]): 2}, "comment": "Правильно своїми словами"}, headers=teacher).json()
    assert reviewed["passed"] and reviewed["status"] == "graded"
    assert client.get("/api/me/enrollments", headers=student).json()[0]["status"] == "completed"
