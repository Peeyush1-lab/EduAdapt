"""Shared SQLAlchemy models for all 14 tables defined in the Design Document."""
from datetime import datetime

from sqlalchemy import (
    Boolean, Column, DateTime, Float, ForeignKey, Integer, String, Text, UniqueConstraint,
)
from sqlalchemy.orm import relationship

from database import Base


def _now():
    return datetime.utcnow()


class Role(Base):
    __tablename__ = "roles"
    id = Column(Integer, primary_key=True)
    name = Column(String(20), unique=True, nullable=False)  # teacher | student


class User(Base):
    __tablename__ = "users"
    id = Column(Integer, primary_key=True)
    full_name = Column(String(120), nullable=False)
    email = Column(String(255), unique=True, index=True, nullable=False)
    hashed_password = Column(String(255), nullable=False)
    role_id = Column(Integer, ForeignKey("roles.id"), nullable=False)
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=_now)
    role = relationship("Role")


class Document(Base):
    __tablename__ = "documents"
    id = Column(Integer, primary_key=True)
    owner_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    filename = Column(String(255), nullable=False)
    stored_path = Column(String(500), nullable=False)
    file_type = Column(String(10), nullable=False)
    size_bytes = Column(Integer, default=0)
    status = Column(String(20), default="uploaded")  # uploaded | processing | processed | failed
    error_message = Column(Text, nullable=True)
    created_at = Column(DateTime, default=_now)
    chunks = relationship("DocumentChunk", cascade="all, delete-orphan", back_populates="document")
    topics = relationship("Topic", cascade="all, delete-orphan", back_populates="document")


class Topic(Base):
    __tablename__ = "topics"
    id = Column(Integer, primary_key=True)
    document_id = Column(Integer, ForeignKey("documents.id"), nullable=False)
    name = Column(String(200), nullable=False)
    keywords = Column(Text, default="")
    document = relationship("Document", back_populates="topics")


class DocumentChunk(Base):
    __tablename__ = "document_chunks"
    id = Column(Integer, primary_key=True)
    document_id = Column(Integer, ForeignKey("documents.id"), nullable=False)
    topic_id = Column(Integer, ForeignKey("topics.id"), nullable=True)
    chunk_index = Column(Integer, nullable=False)
    page_number = Column(Integer, nullable=True)
    text = Column(Text, nullable=False)
    document = relationship("Document", back_populates="chunks")


class Question(Base):
    __tablename__ = "questions"
    id = Column(Integer, primary_key=True)
    document_id = Column(Integer, ForeignKey("documents.id"), nullable=True)
    chunk_id = Column(Integer, ForeignKey("document_chunks.id"), nullable=True)
    topic_id = Column(Integer, ForeignKey("topics.id"), nullable=True)
    created_by = Column(Integer, ForeignKey("users.id"), nullable=False)
    text = Column(Text, nullable=False)
    explanation = Column(Text, default="")
    difficulty = Column(String(10), default="medium")  # easy | medium | hard
    status = Column(String(10), default="pending")  # pending | approved | rejected
    duplicate_of = Column(Integer, nullable=True)
    similarity = Column(Float, nullable=True)
    created_at = Column(DateTime, default=_now)
    options = relationship(
        "QuestionOption", cascade="all, delete-orphan", back_populates="question",
        order_by="QuestionOption.position",
    )
    topic = relationship("Topic")


class QuestionOption(Base):
    __tablename__ = "question_options"
    id = Column(Integer, primary_key=True)
    question_id = Column(Integer, ForeignKey("questions.id"), nullable=False)
    position = Column(Integer, nullable=False)
    text = Column(Text, nullable=False)
    is_correct = Column(Boolean, default=False)
    question = relationship("Question", back_populates="options")


class Assessment(Base):
    __tablename__ = "assessments"
    id = Column(Integer, primary_key=True)
    teacher_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    title = Column(String(200), nullable=False)
    description = Column(Text, default="")
    duration_minutes = Column(Integer, default=30)
    marks_per_question = Column(Float, default=1.0)
    available_from = Column(DateTime, nullable=True)
    available_until = Column(DateTime, nullable=True)
    created_at = Column(DateTime, default=_now)
    questions = relationship("AssessmentQuestion", cascade="all, delete-orphan", back_populates="assessment")
    assignments = relationship("Assignment", cascade="all, delete-orphan", back_populates="assessment")


class AssessmentQuestion(Base):
    __tablename__ = "assessment_questions"
    __table_args__ = (UniqueConstraint("assessment_id", "question_id"),)
    id = Column(Integer, primary_key=True)
    assessment_id = Column(Integer, ForeignKey("assessments.id"), nullable=False)
    question_id = Column(Integer, ForeignKey("questions.id"), nullable=False)
    position = Column(Integer, default=0)
    assessment = relationship("Assessment", back_populates="questions")
    question = relationship("Question")


class Assignment(Base):
    __tablename__ = "assignments"
    __table_args__ = (UniqueConstraint("assessment_id", "student_id"),)
    id = Column(Integer, primary_key=True)
    assessment_id = Column(Integer, ForeignKey("assessments.id"), nullable=False)
    student_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    assigned_at = Column(DateTime, default=_now)
    status = Column(String(15), default="assigned")  # assigned | completed
    assessment = relationship("Assessment", back_populates="assignments")
    student = relationship("User")


class StudentAttempt(Base):
    __tablename__ = "student_attempts"
    id = Column(Integer, primary_key=True)
    assignment_id = Column(Integer, ForeignKey("assignments.id"), nullable=False)
    assessment_id = Column(Integer, ForeignKey("assessments.id"), nullable=False)
    student_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    score = Column(Float, default=0.0)
    total_marks = Column(Float, default=0.0)
    percentage = Column(Float, default=0.0)
    started_at = Column(DateTime, default=_now)
    submitted_at = Column(DateTime, nullable=True)
    responses = relationship("StudentResponse", cascade="all, delete-orphan", back_populates="attempt")
    assessment = relationship("Assessment")


class StudentResponse(Base):
    __tablename__ = "student_responses"
    id = Column(Integer, primary_key=True)
    attempt_id = Column(Integer, ForeignKey("student_attempts.id"), nullable=False)
    question_id = Column(Integer, ForeignKey("questions.id"), nullable=False)
    selected_option_id = Column(Integer, ForeignKey("question_options.id"), nullable=True)
    is_correct = Column(Boolean, default=False)
    attempt = relationship("StudentAttempt", back_populates="responses")
    question = relationship("Question")


class Performance(Base):
    """Per-student, per-topic aggregated performance."""
    __tablename__ = "performance"
    __table_args__ = (UniqueConstraint("student_id", "topic_id"),)
    id = Column(Integer, primary_key=True)
    student_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    topic_id = Column(Integer, ForeignKey("topics.id"), nullable=False)
    attempted = Column(Integer, default=0)
    correct = Column(Integer, default=0)
    accuracy = Column(Float, default=0.0)
    recommended_difficulty = Column(String(10), default="medium")
    updated_at = Column(DateTime, default=_now, onupdate=_now)
    topic = relationship("Topic")


class Recommendation(Base):
    __tablename__ = "recommendations"
    id = Column(Integer, primary_key=True)
    student_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    topic_id = Column(Integer, ForeignKey("topics.id"), nullable=True)
    message = Column(Text, nullable=False)
    priority = Column(Integer, default=1)  # 1 = highest
    recommended_difficulty = Column(String(10), default="medium")
    created_at = Column(DateTime, default=_now)
    topic = relationship("Topic")
