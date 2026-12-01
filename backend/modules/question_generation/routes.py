from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from database import get_db
from modules.question_generation import service
from shared.models.models import Question, QuestionOption, User
from shared.schemas.schemas import GenerateRequest, QuestionOut, QuestionUpdate
from shared.utilities.security import require_teacher

router = APIRouter(prefix="/api/questions", tags=["Questions"])


def _get_question(db: Session, qid: int) -> Question:
    q = db.get(Question, qid)
    if not q:
        raise HTTPException(status_code=404, detail="Question not found")
    return q


@router.post("/generate", response_model=List[QuestionOut], status_code=201)
def generate(req: GenerateRequest, user: User = Depends(require_teacher), db: Session = Depends(get_db)):
    return service.generate_and_store(db, user.id, req)


@router.get("", response_model=List[QuestionOut])
def list_questions(
    status: Optional[str] = None, document_id: Optional[int] = None, topic_id: Optional[int] = None,
    difficulty: Optional[str] = None, user: User = Depends(require_teacher), db: Session = Depends(get_db),
):
    query = db.query(Question).filter(Question.created_by == user.id)
    if status:
        query = query.filter(Question.status == status)
    if document_id:
        query = query.filter(Question.document_id == document_id)
    if topic_id:
        query = query.filter(Question.topic_id == topic_id)
    if difficulty:
        query = query.filter(Question.difficulty == difficulty)
    return [service.question_to_out(q) for q in query.order_by(Question.id.desc()).all()]


@router.get("/{qid}", response_model=QuestionOut)
def get_question(qid: int, user: User = Depends(require_teacher), db: Session = Depends(get_db)):
    q = _get_question(db, qid)
    if q.created_by != user.id:
        raise HTTPException(status_code=404, detail="Question not found")
    return service.question_to_out(q)


@router.put("/{qid}", response_model=QuestionOut)
def update_question(qid: int, data: QuestionUpdate, user: User = Depends(require_teacher), db: Session = Depends(get_db)):
    q = _get_question(db, qid)
    if q.created_by != user.id:
        raise HTTPException(status_code=404, detail="Question not found")
    if data.text is not None:
        q.text = data.text
    if data.explanation is not None:
        q.explanation = data.explanation
    if data.difficulty is not None:
        if data.difficulty not in ("easy", "medium", "hard"):
            raise HTTPException(status_code=422, detail="difficulty must be easy, medium or hard")
        q.difficulty = data.difficulty
    if data.options is not None:
        q.options = [QuestionOption(position=i, text=o.text, is_correct=o.is_correct) for i, o in enumerate(data.options)]
    db.commit()
    db.refresh(q)
    return service.question_to_out(q)


def _set_status(db: Session, qid: int, user: User, status: str) -> QuestionOut:
    q = _get_question(db, qid)
    if q.created_by != user.id:
        raise HTTPException(status_code=404, detail="Question not found")
    q.status = status
    db.commit()
    db.refresh(q)
    return service.question_to_out(q)


@router.post("/{qid}/approve", response_model=QuestionOut)
def approve(qid: int, user: User = Depends(require_teacher), db: Session = Depends(get_db)):
    return _set_status(db, qid, user, "approved")


@router.post("/{qid}/reject", response_model=QuestionOut)
def reject(qid: int, user: User = Depends(require_teacher), db: Session = Depends(get_db)):
    return _set_status(db, qid, user, "rejected")
