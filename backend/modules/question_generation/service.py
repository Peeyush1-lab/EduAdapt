from typing import List, Optional

from fastapi import HTTPException
from sqlalchemy.orm import Session

from modules.assessment_management.similarity import find_duplicate
from modules.question_generation import granite_client
from shared.models.models import Document, DocumentChunk, Question, QuestionOption, Topic
from shared.schemas.schemas import GenerateRequest, QuestionOut

MAX_CONTEXT_CHARS = 6000


def question_to_out(q: Question) -> QuestionOut:
    return QuestionOut(
        id=q.id, document_id=q.document_id, topic_id=q.topic_id,
        topic_name=q.topic.name if q.topic else None, text=q.text, explanation=q.explanation or "",
        difficulty=q.difficulty, status=q.status, duplicate_of=q.duplicate_of, similarity=q.similarity,
        options=[{"id": o.id, "position": o.position, "text": o.text, "is_correct": o.is_correct} for o in q.options],
    )


def select_chunks(db: Session, document_id: int, topic_id: Optional[int]) -> List[DocumentChunk]:
    query = db.query(DocumentChunk).filter_by(document_id=document_id)
    if topic_id:
        query = query.filter_by(topic_id=topic_id)
    chunks = query.order_by(DocumentChunk.chunk_index).all()
    # Spread selection across the document so questions cover different parts
    selected, total = [], 0
    step = max(1, len(chunks) // 4)
    for c in chunks[::step] + chunks:
        if c in selected:
            continue
        if total + len(c.text) > MAX_CONTEXT_CHARS and selected:
            break
        selected.append(c)
        total += len(c.text)
    return selected


def _topic_for_text(q_text: str, chunks: List[DocumentChunk]) -> DocumentChunk:
    """Attribute a generated question to the chunk with the most word overlap."""
    words = set(q_text.lower().split())
    return max(chunks, key=lambda c: len(words & set(c.text.lower().split())))


def generate_and_store(db: Session, user_id: int, req: GenerateRequest) -> List[QuestionOut]:
    doc = db.get(Document, req.document_id)
    if not doc or doc.owner_id != user_id:
        raise HTTPException(status_code=404, detail="Document not found")
    if doc.status != "processed":
        raise HTTPException(status_code=409, detail=f"Document is not processed (status: {doc.status})")
    chunks = select_chunks(db, doc.id, req.topic_id)
    if not chunks:
        raise HTTPException(status_code=422, detail="No content available for the selected topic")
    topic = db.get(Topic, req.topic_id) if req.topic_id else None
    context = "\n\n".join(c.text for c in chunks)
    generated = granite_client.generate_questions(context, req.num_questions, req.difficulty, topic.name if topic else None)

    existing = [(q.id, q.text) for q in db.query(Question).filter(Question.status != "rejected").all()]
    saved: List[Question] = []
    for g in generated:
        source = _topic_for_text(g.question + " " + " ".join(g.options), chunks)
        dup = find_duplicate(g.question, existing)
        q = Question(
            document_id=doc.id, chunk_id=source.id, topic_id=source.topic_id, created_by=user_id,
            text=g.question, explanation=g.explanation, difficulty=g.difficulty or req.difficulty,
            duplicate_of=dup[0] if dup else None, similarity=dup[1] if dup else None,
        )
        q.options = [QuestionOption(position=i, text=t, is_correct=(i == g.correct_index)) for i, t in enumerate(g.options)]
        db.add(q)
        db.flush()
        existing.append((q.id, q.text))
        saved.append(q)
    db.commit()
    for q in saved:
        db.refresh(q)
    return [question_to_out(q) for q in saved]
