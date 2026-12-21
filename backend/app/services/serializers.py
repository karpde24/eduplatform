"""Перетворення ORM-об'єктів у JSON-відповіді API."""
from app.models import Certificate, Course, Enrollment, Notification, TestAttempt, User
from app.patterns.composite import build_course_tree
from app.patterns.state import EnrollmentContext

LEVEL_TITLES = {"beginner": "Початковий", "intermediate": "Середній", "advanced": "Просунутий"}


def user_out(u: User) -> dict:
    return {"id": u.id, "email": u.email, "full_name": u.full_name, "role": u.role,
            "bio": u.bio, "is_active": u.is_active, "created_at": u.created_at.isoformat()}


def course_card(c: Course, rating: tuple | None = None, students: int | None = None) -> dict:
    tree = build_course_tree(c)
    data = {
        "id": c.id, "title": c.title, "short_description": c.short_description,
        "level": c.level, "level_title": LEVEL_TITLES.get(c.level, c.level),
        "price": c.price, "status": c.status,
        "category": {"id": c.category.id, "name": c.category.name, "slug": c.category.slug},
        "teacher": {"id": c.teacher.id, "full_name": c.teacher.full_name},
        "duration_min": tree.duration(), "lesson_count": tree.lesson_count(),
        "module_count": len(c.modules),
    }
    if rating is not None:
        data["rating"], data["reviews_count"] = rating
    if students is not None:
        data["students"] = students
    return data


def course_detail(c: Course, rating, students) -> dict:
    data = course_card(c, rating, students)
    data["description"] = c.description
    data["teacher"]["bio"] = c.teacher.bio
    data["program"] = build_course_tree(c).to_dict()
    data["reviews"] = [
        {"user": r.user.full_name, "rating": r.rating, "comment": r.comment,
         "created_at": r.created_at.isoformat()}
        for r in sorted(c.reviews, key=lambda r: r.created_at, reverse=True)[:10]
    ]
    return data


def enrollment_out(e: Enrollment) -> dict:
    tree = build_course_tree(e.course)
    ctx = EnrollmentContext(e)
    return {
        "id": e.id, "status": e.status, "status_title": ctx.state.title,
        "enrolled_at": e.enrolled_at.isoformat(),
        "completed_at": e.completed_at.isoformat() if e.completed_at else None,
        "price_paid": e.price_paid,
        "progress": tree.progress(e.completed_lesson_ids),
        "lessons_done": len(e.completed_lesson_ids & tree.lesson_ids()),
        "lesson_count": tree.lesson_count(),
        "certificate": e.certificate.number if e.certificate else None,
        "course": {"id": e.course.id, "title": e.course.title, "category": e.course.category.name,
                   "teacher": e.course.teacher.full_name, "level": e.course.level},
    }


def certificate_out(c: Certificate) -> dict:
    return {
        "number": c.number, "issued_at": c.issued_at.isoformat(), "final_score": c.final_score,
        "student": c.user.full_name, "course": c.course.title, "course_id": c.course_id,
        "teacher": c.course.teacher.full_name, "category": c.course.category.name,
        "duration_min": build_course_tree(c.course).duration(),
    }


def attempt_out(a: TestAttempt, with_answers: bool = False) -> dict:
    data = {
        "id": a.id, "lesson_id": a.lesson_id, "lesson_title": a.lesson.title,
        "course_id": a.lesson.module.course_id, "course_title": a.lesson.module.course.title,
        "student": a.user.full_name, "score": a.score, "max_score": a.max_score,
        "percent": a.percent, "passed": a.passed, "status": a.status,
        "teacher_comment": a.teacher_comment, "created_at": a.created_at.isoformat(),
    }
    if with_answers:
        by_id = {d["question_id"]: d for d in a.details}
        data["questions"] = []
        for q in a.lesson.questions:
            ans = a.answers.get(str(q.id))
            opts = {o.id: o.text for o in q.options}
            if q.qtype == "text":
                shown = ans or ""
            elif isinstance(ans, list):
                shown = ", ".join(opts.get(int(x), "?") for x in ans)
            else:
                shown = opts.get(int(ans), "—") if ans not in (None, "") else "—"
            d = by_id.get(q.id, {})
            data["questions"].append({
                "id": q.id, "text": q.text, "qtype": q.qtype, "answer": shown,
                "expected": q.correct_text if q.qtype == "text" else ", ".join(o.text for o in q.options if o.is_correct),
                "points": d.get("points", 0), "max_points": q.points, "needs_review": d.get("needs_review", False),
            })
    return data


def notification_out(n: Notification) -> dict:
    return {"id": n.id, "title": n.title, "message": n.message, "kind": n.kind, "link": n.link,
            "is_read": n.is_read, "created_at": n.created_at.isoformat()}
