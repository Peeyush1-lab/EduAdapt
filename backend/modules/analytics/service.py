"""Analytics engine (Pandas/NumPy). Teacher analytics are scoped to the teacher's own assessments;
student analytics to the student's own records."""
import numpy as np
import pandas as pd
from sqlalchemy.orm import Session

from shared.models.models import (
    Assessment, Document, Performance, Question, StudentAttempt, StudentResponse, Topic, User,
)


def _attempts_df(db: Session, teacher_id: int) -> pd.DataFrame:
    rows = (
        db.query(StudentAttempt, Assessment, User)
        .join(Assessment, Assessment.id == StudentAttempt.assessment_id)
        .join(User, User.id == StudentAttempt.student_id)
        .filter(Assessment.teacher_id == teacher_id, StudentAttempt.submitted_at.isnot(None)).all()
    )
    return pd.DataFrame([
        {"attempt_id": at.id, "assessment_id": a.id, "assessment": a.title, "student_id": u.id,
         "student": u.full_name, "percentage": at.percentage, "submitted_at": at.submitted_at}
        for at, a, u in rows
    ], columns=["attempt_id", "assessment_id", "assessment", "student_id", "student", "percentage", "submitted_at"])


def teacher_overview(db: Session, teacher_id: int) -> dict:
    df = _attempts_df(db, teacher_id)
    q_base = db.query(Question).filter(Question.created_by == teacher_id)
    return {
        "documents": db.query(Document).filter_by(owner_id=teacher_id).count(),
        "questions_generated": q_base.count(),
        "pending_approvals": q_base.filter(Question.status == "pending").count(),
        "approved_questions": q_base.filter(Question.status == "approved").count(),
        "assessments": db.query(Assessment).filter_by(teacher_id=teacher_id).count(),
        "attempts": int(len(df)),
        "average_score": round(float(df["percentage"].mean()), 2) if len(df) else 0.0,
        "students_attempted": int(df["student_id"].nunique()) if len(df) else 0,
    }


def assessment_analytics(db: Session, teacher_id: int) -> list:
    df = _attempts_df(db, teacher_id)
    if df.empty:
        return []
    g = df.groupby(["assessment_id", "assessment"])["percentage"]
    out = g.agg(attempts="count", average="mean", highest="max", lowest="min", median="median").reset_index()
    out["pass_rate"] = df.groupby("assessment_id")["percentage"].apply(lambda s: float((s >= 40).mean() * 100)).values
    return [
        {"assessment_id": int(r.assessment_id), "title": r.assessment, "attempts": int(r.attempts),
         "average": round(float(r.average), 2), "highest": float(r.highest), "lowest": float(r.lowest),
         "median": round(float(r.median), 2), "pass_rate": round(float(r.pass_rate), 2)}
        for r in out.itertuples()
    ]


def topic_analytics(db: Session, teacher_id: int) -> list:
    rows = (
        db.query(StudentResponse.is_correct, Topic.id, Topic.name)
        .join(StudentAttempt, StudentAttempt.id == StudentResponse.attempt_id)
        .join(Assessment, Assessment.id == StudentAttempt.assessment_id)
        .join(Question, Question.id == StudentResponse.question_id)
        .join(Topic, Topic.id == Question.topic_id)
        .filter(Assessment.teacher_id == teacher_id).all()
    )
    if not rows:
        return []
    df = pd.DataFrame(rows, columns=["is_correct", "topic_id", "topic"])
    g = df.groupby(["topic_id", "topic"])["is_correct"].agg(attempted="count", correct="sum").reset_index()
    g["accuracy"] = np.round(100.0 * g["correct"] / g["attempted"], 2)
    g = g.sort_values("accuracy")
    return [
        {"topic_id": int(r.topic_id), "topic_name": r.topic, "attempted": int(r.attempted),
         "correct": int(r.correct), "accuracy": float(r.accuracy)}
        for r in g.itertuples()
    ]


def student_leaderboard(db: Session, teacher_id: int) -> list:
    df = _attempts_df(db, teacher_id)
    if df.empty:
        return []
    g = df.groupby(["student_id", "student"])["percentage"].agg(attempts="count", average="mean").reset_index()
    g = g.sort_values("average")
    return [
        {"student_id": int(r.student_id), "student": r.student, "attempts": int(r.attempts),
         "average": round(float(r.average), 2)}
        for r in g.itertuples()
    ]


def student_progress(db: Session, student_id: int) -> dict:
    attempts = (
        db.query(StudentAttempt).filter(StudentAttempt.student_id == student_id, StudentAttempt.submitted_at.isnot(None))
        .order_by(StudentAttempt.submitted_at).all()
    )
    series = [{"attempt_id": a.id, "title": a.assessment.title, "percentage": a.percentage,
               "submitted_at": a.submitted_at.isoformat()} for a in attempts]
    pcts = np.array([a.percentage for a in attempts], dtype=float)
    trend = "not_enough_data"
    if len(pcts) >= 2:
        slope = float(np.polyfit(np.arange(len(pcts)), pcts, 1)[0])
        trend = "improving" if slope > 1 else "declining" if slope < -1 else "steady"
    perfs = db.query(Performance).filter_by(student_id=student_id).all()
    return {
        "series": series,
        "average": round(float(pcts.mean()), 2) if len(pcts) else 0.0,
        "best": float(pcts.max()) if len(pcts) else 0.0,
        "trend": trend,
        "topics": [{"topic_name": p.topic.name, "accuracy": p.accuracy, "attempted": p.attempted} for p in perfs],
    }


def student_overview(db: Session, student_id: int) -> dict:
    from shared.models.models import Assignment

    assigned = db.query(Assignment).filter_by(student_id=student_id)
    prog = student_progress(db, student_id)
    return {
        "assigned": assigned.filter(Assignment.status == "assigned").count(),
        "completed": assigned.filter(Assignment.status == "completed").count(),
        "average": prog["average"], "best": prog["best"], "trend": prog["trend"],
        "recent_scores": prog["series"][-5:],
    }
