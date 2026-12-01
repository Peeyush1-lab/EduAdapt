from typing import List

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from database import get_db
from modules.assessment_management import service
from modules.learning_engine.service import build_result, evaluate_submission
from shared.models.models import Assessment, Assignment, User
from shared.schemas.schemas import (
    AssessmentCreate, AssessmentDetail, AssessmentOut, AssignRequest, ResultOut, SubmitRequest,
)
from shared.utilities.security import get_current_user, require_student, require_teacher

router = APIRouter(prefix="/api/assessments", tags=["Assessments"])


def _teacher_assessment(db: Session, aid: int, teacher: User) -> Assessment:
    a = db.get(Assessment, aid)
    if not a or a.teacher_id != teacher.id:
        raise HTTPException(status_code=404, detail="Assessment not found")
    return a


@router.post("", response_model=AssessmentOut, status_code=201)
def create(data: AssessmentCreate, user: User = Depends(require_teacher), db: Session = Depends(get_db)):
    return service.to_out(service.create_assessment(db, user, data))


@router.get("", response_model=List[AssessmentOut])
def list_assessments(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    if user.role.name == "teacher":
        items = db.query(Assessment).filter_by(teacher_id=user.id).order_by(Assessment.id.desc()).all()
        return [service.to_out(a) for a in items]
    rows = db.query(Assignment).filter_by(student_id=user.id).order_by(Assignment.id.desc()).all()
    out = []
    for asg in rows:
        attempt = service.attempt_for(db, asg.id)
        out.append(service.to_out(asg.assessment, asg, attempt.id if attempt else None))
    return out


@router.get("/{aid}", response_model=AssessmentDetail)
def get_assessment(aid: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    if user.role.name == "teacher":
        a = _teacher_assessment(db, aid, user)
    else:
        asg = service.student_assignment(db, aid, user.id)
        service.check_availability(asg.assessment)
        a = asg.assessment
    return service.to_detail(a)


@router.post("/{aid}/assign")
def assign(aid: int, data: AssignRequest, user: User = Depends(require_teacher), db: Session = Depends(get_db)):
    a = _teacher_assessment(db, aid, user)
    new_ids = service.assign(db, a, data.student_ids)
    return {"success": True, "assigned_student_ids": new_ids, "already_assigned": len(set(data.student_ids)) - len(new_ids)}


@router.post("/{aid}/submit", response_model=ResultOut)
def submit(aid: int, data: SubmitRequest, user: User = Depends(require_student), db: Session = Depends(get_db)):
    asg = service.student_assignment(db, aid, user.id)
    service.check_availability(asg.assessment)
    attempt = evaluate_submission(db, asg.assessment, asg, user.id, data)
    return build_result(db, attempt)
