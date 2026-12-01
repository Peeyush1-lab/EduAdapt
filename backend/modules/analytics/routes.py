from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from database import get_db
from modules.analytics import service
from shared.models.models import User
from shared.utilities.security import get_current_user

router = APIRouter(prefix="/api/analytics", tags=["Analytics"])


@router.get("/overview")
def overview(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    if user.role.name == "teacher":
        return {"role": "teacher", **service.teacher_overview(db, user.id)}
    return {"role": "student", **service.student_overview(db, user.id)}


@router.get("/topics")
def topics(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    if user.role.name == "teacher":
        return service.topic_analytics(db, user.id)
    return service.student_progress(db, user.id)["topics"]


@router.get("/assessments")
def assessments(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    if user.role.name == "teacher":
        return {"assessments": service.assessment_analytics(db, user.id),
                "students": service.student_leaderboard(db, user.id)}
    return {"assessments": service.student_progress(db, user.id)["series"], "students": []}


@router.get("/progress")
def progress(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return service.student_progress(db, user.id)
