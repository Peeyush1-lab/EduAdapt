"""Evaluation engine: scoring, topic-wise performance, adaptive difficulty and recommendations."""
from datetime import datetime
from typing import Dict, List

from fastapi import HTTPException
from sqlalchemy.orm import Session

from config import settings
from shared.models.models import (
    Assessment, Assignment, Performance, Question, QuestionOption, Recommendation, StudentAttempt,
    StudentResponse, Topic,
)
from shared.schemas.schemas import ResponseResult, ResultOut, SubmitRequest, TopicScore

DIFFICULTIES = ["easy", "medium", "hard"]


def evaluate_submission(db: Session, assessment: Assessment, assignment: Assignment, student_id: int,
                        data: SubmitRequest) -> StudentAttempt:
    if db.query(StudentAttempt).filter_by(assignment_id=assignment.id).first():
        raise HTTPException(status_code=409, detail="You have already submitted this assessment")

    valid_ids = {aq.question_id for aq in assessment.questions}
    submitted = {}
    for r in data.responses:
        if r.question_id not in valid_ids:
            raise HTTPException(status_code=422, detail=f"Question {r.question_id} is not part of this assessment")
        if r.question_id in submitted:
            raise HTTPException(status_code=422, detail=f"Duplicate answer for question {r.question_id}")
        submitted[r.question_id] = r.selected_option_id

    attempt = StudentAttempt(
        assignment_id=assignment.id, assessment_id=assessment.id, student_id=student_id,
        total_marks=assessment.marks_per_question * len(valid_ids),
    )
    db.add(attempt)
    db.flush()

    correct_count = 0
    for aq in assessment.questions:
        q = aq.question
        chosen = submitted.get(q.id)
        option = next((o for o in q.options if o.id == chosen), None) if chosen is not None else None
        if chosen is not None and option is None:
            raise HTTPException(status_code=422, detail=f"Option {chosen} does not belong to question {q.id}")
        is_correct = bool(option and option.is_correct)
        correct_count += is_correct
        db.add(StudentResponse(attempt_id=attempt.id, question_id=q.id, selected_option_id=chosen, is_correct=is_correct))

    attempt.score = correct_count * assessment.marks_per_question
    attempt.percentage = round(100.0 * correct_count / max(len(valid_ids), 1), 2)
    attempt.submitted_at = datetime.utcnow()
    assignment.status = "completed"
    db.flush()
    update_performance(db, student_id, attempt)
    generate_recommendations(db, student_id)
    db.commit()
    db.refresh(attempt)
    return attempt


def adaptive_difficulty(accuracy: float, current: str) -> str:
    """Move one level up when mastery is high, one down when struggling."""
    i = DIFFICULTIES.index(current) if current in DIFFICULTIES else 1
    if accuracy >= settings.STRONG_TOPIC_THRESHOLD:
        i = min(i + 1, 2)
    elif accuracy < settings.WEAK_TOPIC_THRESHOLD:
        i = max(i - 1, 0)
    return DIFFICULTIES[i]


def update_performance(db: Session, student_id: int, attempt: StudentAttempt) -> None:
    per_topic: Dict[int, List[bool]] = {}
    for r in attempt.responses:
        topic_id = r.question.topic_id
        if topic_id:
            per_topic.setdefault(topic_id, []).append(r.is_correct)
    for topic_id, results in per_topic.items():
        perf = db.query(Performance).filter_by(student_id=student_id, topic_id=topic_id).first()
        if not perf:
            perf = Performance(student_id=student_id, topic_id=topic_id, attempted=0, correct=0,
                               recommended_difficulty="medium")
            db.add(perf)
        perf.attempted = (perf.attempted or 0) + len(results)
        perf.correct = (perf.correct or 0) + sum(results)
        perf.accuracy = round(100.0 * perf.correct / perf.attempted, 2)
        perf.recommended_difficulty = adaptive_difficulty(perf.accuracy, perf.recommended_difficulty)
    db.flush()


def classify(accuracy: float) -> str:
    if accuracy >= settings.STRONG_TOPIC_THRESHOLD:
        return "strong"
    if accuracy < settings.WEAK_TOPIC_THRESHOLD:
        return "weak"
    return "moderate"


def generate_recommendations(db: Session, student_id: int) -> List[Recommendation]:
    db.query(Recommendation).filter_by(student_id=student_id).delete()
    perfs = db.query(Performance).filter_by(student_id=student_id).order_by(Performance.accuracy).all()
    recs: List[Recommendation] = []
    for rank, p in enumerate(perfs, start=1):
        level = classify(p.accuracy)
        name = p.topic.name if p.topic else "this topic"
        if level == "weak":
            msg = (f"Revise '{name}': you answered {p.correct}/{p.attempted} correctly ({p.accuracy:.0f}%). "
                   f"Re-read the source material and practise {p.recommended_difficulty} questions first.")
            prio = 1
        elif level == "moderate":
            msg = (f"Keep practising '{name}' ({p.accuracy:.0f}%). "
                   f"Try more {p.recommended_difficulty} questions to consolidate understanding.")
            prio = 2
        else:
            msg = (f"Strong on '{name}' ({p.accuracy:.0f}%). "
                   f"Challenge yourself with {p.recommended_difficulty} questions.")
            prio = 3
        recs.append(Recommendation(student_id=student_id, topic_id=p.topic_id, message=msg, priority=prio,
                                   recommended_difficulty=p.recommended_difficulty))
    db.add_all(recs)
    db.flush()
    return recs


def build_result(db: Session, attempt: StudentAttempt) -> ResultOut:
    topics: Dict[int, TopicScore] = {}
    responses = []
    for r in attempt.responses:
        q: Question = r.question
        correct_opt = next((o.id for o in q.options if o.is_correct), None)
        tname = q.topic.name if q.topic else "General"
        key = q.topic_id or 0
        ts = topics.setdefault(key, TopicScore(topic_id=q.topic_id, topic_name=tname, attempted=0, correct=0, accuracy=0))
        ts.attempted += 1
        ts.correct += int(r.is_correct)
        responses.append(ResponseResult(
            question_id=q.id, question_text=q.text, topic_name=tname, selected_option_id=r.selected_option_id,
            correct_option_id=correct_opt, is_correct=r.is_correct, explanation=q.explanation or "",
        ))
    for ts in topics.values():
        ts.accuracy = round(100.0 * ts.correct / ts.attempted, 2)
    return ResultOut(
        attempt_id=attempt.id, assessment_id=attempt.assessment_id, assessment_title=attempt.assessment.title,
        student_id=attempt.student_id, score=attempt.score, total_marks=attempt.total_marks,
        percentage=attempt.percentage, submitted_at=attempt.submitted_at,
        topic_breakdown=sorted(topics.values(), key=lambda t: t.accuracy), responses=responses,
    )
