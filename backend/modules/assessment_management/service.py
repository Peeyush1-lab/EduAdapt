from datetime import datetime
from typing import List

from fastapi import HTTPException
from sqlalchemy.orm import Session

from shared.models.models import (
    Assessment, AssessmentQuestion, Assignment, Question, StudentAttempt, User,
)
from shared.schemas.schemas import AssessmentCreate, AssessmentDetail, AssessmentOut


def create_assessment(db: Session, teacher: User, data: AssessmentCreate) -> Assessment:
    ids = list(dict.fromkeys(data.question_ids))
    questions = db.query(Question).filter(Question.id.in_(ids)).all()
    if len(questions) != len(ids):
        raise HTTPException(status_code=404, detail="One or more questions were not found")
    not_approved = [q.id for q in questions if q.status != "approved"]
    if not_approved:
        raise HTTPException(status_code=422, detail=f"Only approved questions can be used. Not approved: {not_approved}")
    if data.available_from and data.available_until and data.available_until <= data.available_from:
        raise HTTPException(status_code=422, detail="available_until must be after available_from")
    a = Assessment(
        teacher_id=teacher.id, title=data.title, description=data.description,
        duration_minutes=data.duration_minutes, marks_per_question=data.marks_per_question,
        available_from=data.available_from, available_until=data.available_until,
    )
    a.questions = [AssessmentQuestion(question_id=qid, position=i) for i, qid in enumerate(ids)]
    db.add(a)
    db.commit()
    db.refresh(a)
    return a


def assign(db: Session, assessment: Assessment, student_ids: List[int]) -> List[int]:
    students = db.query(User).filter(User.id.in_(student_ids)).all()
    valid = [s for s in students if s.role.name == "student"]
    if len(valid) != len(set(student_ids)):
        raise HTTPException(status_code=422, detail="All assignees must be existing student accounts")
    already = {a.student_id for a in assessment.assignments}
    new_ids = []
    for s in valid:
        if s.id not in already:
            db.add(Assignment(assessment_id=assessment.id, student_id=s.id))
            new_ids.append(s.id)
    db.commit()
    return new_ids


def to_out(a: Assessment, assignment: Assignment = None, attempt_id: int = None) -> AssessmentOut:
    return AssessmentOut(
        id=a.id, title=a.title, description=a.description or "", duration_minutes=a.duration_minutes,
        marks_per_question=a.marks_per_question, available_from=a.available_from,
        available_until=a.available_until, question_count=len(a.questions),
        status=assignment.status if assignment else None, attempt_id=attempt_id,
    )


def to_detail(a: Assessment) -> AssessmentDetail:
    """Student-facing detail: options WITHOUT is_correct (answer key stays server-side)."""
    ordered = sorted(a.questions, key=lambda aq: aq.position)
    qs = [
        {
            "id": aq.question.id, "topic_name": aq.question.topic.name if aq.question.topic else None,
            "text": aq.question.text, "difficulty": aq.question.difficulty,
            "options": [{"id": o.id, "position": o.position, "text": o.text} for o in aq.question.options],
        }
        for aq in ordered
    ]
    base = to_out(a)
    return AssessmentDetail(**base.model_dump(), questions=qs)


def check_availability(a: Assessment) -> None:
    now = datetime.utcnow()
    if a.available_from and now < a.available_from:
        raise HTTPException(status_code=403, detail="This assessment is not available yet")
    if a.available_until and now > a.available_until:
        raise HTTPException(status_code=403, detail="This assessment is no longer available")


def student_assignment(db: Session, assessment_id: int, student_id: int) -> Assignment:
    asg = db.query(Assignment).filter_by(assessment_id=assessment_id, student_id=student_id).first()
    if not asg:
        raise HTTPException(status_code=403, detail="This assessment is not assigned to you")
    return asg


def attempt_for(db: Session, assignment_id: int):
    return db.query(StudentAttempt).filter_by(assignment_id=assignment_id).first()
