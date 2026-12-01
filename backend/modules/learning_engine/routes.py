from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from database import get_db
from modules.learning_engine.service import build_result, classify
from shared.models.models import Assessment, Performance, Recommendation, StudentAttempt, User
from shared.schemas.schemas import RecommendationOut, ResultOut
from shared.utilities.security import get_current_user, require_student

router = APIRouter(prefix="/api", tags=["Evaluation & Learning"])


def _can_view_student(db: Session, viewer: User, student_id: int) -> None:
    """Students see only themselves; teachers see only students assigned to their assessments."""
    if viewer.role.name == "student":
        if viewer.id != student_id:
            raise HTTPException(status_code=403, detail="You can only view your own records")
        return
    owns = (
        db.query(StudentAttempt).join(Assessment, Assessment.id == StudentAttempt.assessment_id)
        .filter(Assessment.teacher_id == viewer.id, StudentAttempt.student_id == student_id).first()
    )
    if not owns:
        raise HTTPException(status_code=403, detail="This student has no attempts on your assessments")


@router.get("/results/{attempt_id}", response_model=ResultOut)
def get_result(attempt_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    attempt = db.get(StudentAttempt, attempt_id)
    if not attempt:
        raise HTTPException(status_code=404, detail="Result not found")
    if user.role.name == "student" and attempt.student_id != user.id:
        raise HTTPException(status_code=403, detail="You can only view your own results")
    if user.role.name == "teacher" and attempt.assessment.teacher_id != user.id:
        raise HTTPException(status_code=403, detail="Not your assessment")
    return build_result(db, attempt)


def _performance_payload(db: Session, student_id: int) -> dict:
    perfs = db.query(Performance).filter_by(student_id=student_id).all()
    attempts = db.query(StudentAttempt).filter(
        StudentAttempt.student_id == student_id, StudentAttempt.submitted_at.isnot(None)
    ).order_by(StudentAttempt.submitted_at).all()
    topics = [
        {"topic_id": p.topic_id, "topic_name": p.topic.name, "attempted": p.attempted, "correct": p.correct,
         "accuracy": p.accuracy, "level": classify(p.accuracy), "recommended_difficulty": p.recommended_difficulty}
        for p in perfs
    ]
    return {
        "student_id": student_id,
        "attempts": [
            {"attempt_id": a.id, "assessment_title": a.assessment.title, "percentage": a.percentage,
             "score": a.score, "total_marks": a.total_marks, "submitted_at": a.submitted_at}
            for a in attempts
        ],
        "average_percentage": round(sum(a.percentage for a in attempts) / len(attempts), 2) if attempts else 0.0,
        "topics": sorted(topics, key=lambda t: t["accuracy"]),
    }


@router.get("/performance/{student_id}")
def student_performance(student_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    _can_view_student(db, user, student_id)
    return _performance_payload(db, student_id)


@router.get("/learning/weak-topics")
def weak_topics(user: User = Depends(require_student), db: Session = Depends(get_db)):
    payload = _performance_payload(db, user.id)
    weak = [t for t in payload["topics"] if t["level"] == "weak"]
    strong = [t for t in payload["topics"] if t["level"] == "strong"]
    return {"weak_topics": weak, "strong_topics": strong}


@router.get("/learning/recommendations", response_model=List[RecommendationOut])
def recommendations(user: User = Depends(require_student), db: Session = Depends(get_db)):
    recs = db.query(Recommendation).filter_by(student_id=user.id).order_by(Recommendation.priority).all()
    return [
        RecommendationOut(id=r.id, topic_id=r.topic_id, topic_name=r.topic.name if r.topic else None,
                          message=r.message, priority=r.priority, recommended_difficulty=r.recommended_difficulty,
                          created_at=r.created_at)
        for r in recs
    ]
