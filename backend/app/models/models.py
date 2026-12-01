"""
backend/app/models/models.py
----------------------------
SQLAlchemy ORM models for all 8 required tables:
1. Users
2. PatientProfiles
3. SymptomAssessments
4. MedicalReports
5. ExtractedLabValues
6. HealthAssessmentResults
7. ChatMessages
8. UserConsents
"""

from datetime import datetime, timezone

from sqlalchemy import Boolean, Column, DateTime, Float, ForeignKey, Integer, String, Text
from sqlalchemy.orm import relationship

from backend.app.core.database import Base


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    full_name = Column(String(120), nullable=False)
    email = Column(String(255), unique=True, nullable=False, index=True)
    password_hash = Column(String(255), nullable=False)
    role = Column(String(30), default="patient", nullable=False)
    is_active = Column(Boolean, default=True, nullable=False)
    created_at = Column(DateTime(timezone=True), default=utc_now, nullable=False)
    updated_at = Column(DateTime(timezone=True), default=utc_now, onupdate=utc_now, nullable=False)

    profile = relationship("PatientProfile", back_populates="user", uselist=False, cascade="all, delete-orphan")
    symptom_assessments = relationship("SymptomAssessment", back_populates="user", cascade="all, delete-orphan")
    medical_reports = relationship("MedicalReport", back_populates="user", cascade="all, delete-orphan")
    combined_assessments = relationship("HealthAssessmentResult", back_populates="user", cascade="all, delete-orphan")
    chat_messages = relationship("ChatMessage", back_populates="user", cascade="all, delete-orphan")
    consents = relationship("UserConsent", back_populates="user", cascade="all, delete-orphan")


class PatientProfile(Base):
    __tablename__ = "patient_profiles"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), unique=True, nullable=False, index=True)
    phone = Column(String(30), nullable=True)
    age = Column(Integer, nullable=True)
    gender = Column(String(30), nullable=True)
    blood_group = Column(String(15), nullable=True)
    known_conditions = Column(Text, nullable=True)
    allergies = Column(Text, nullable=True)
    emergency_contact = Column(String(120), nullable=True)
    created_at = Column(DateTime(timezone=True), default=utc_now, nullable=False)
    updated_at = Column(DateTime(timezone=True), default=utc_now, onupdate=utc_now, nullable=False)

    user = relationship("User", back_populates="profile")


class SymptomAssessment(Base):
    __tablename__ = "symptom_assessments"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    main_symptom = Column(String(120), nullable=False)
    additional_symptoms_json = Column(Text, nullable=False, default="[]")
    normalized_symptoms_json = Column(Text, nullable=False, default="[]")
    duration = Column(String(60), nullable=False)
    severity = Column(String(30), nullable=False)
    age_at_assessment = Column(Integer, nullable=True)
    medical_history_note = Column(Text, nullable=True)
    additional_notes = Column(Text, nullable=True)
    is_emergency = Column(Boolean, default=False, nullable=False, index=True)
    emergency_reasons_json = Column(Text, nullable=False, default="[]")
    associations_json = Column(Text, nullable=False, default="[]")
    precautions_json = Column(Text, nullable=False, default="[]")
    missing_info_json = Column(Text, nullable=False, default="[]")
    recommended_next_step = Column(Text, nullable=False)
    model_version = Column(String(50), nullable=False)
    created_at = Column(DateTime(timezone=True), default=utc_now, nullable=False, index=True)
    updated_at = Column(DateTime(timezone=True), default=utc_now, onupdate=utc_now, nullable=False)

    user = relationship("User", back_populates="symptom_assessments")


class MedicalReport(Base):
    __tablename__ = "medical_reports"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    original_filename = Column(String(255), nullable=False)
    stored_filename = Column(String(255), nullable=False, unique=True)
    file_type = Column(String(30), nullable=False)
    file_size_bytes = Column(Integer, nullable=False)
    report_category = Column(String(80), nullable=False, default="General Laboratory Report")
    extraction_method = Column(String(60), nullable=False)
    raw_text_excerpt = Column(Text, nullable=True)
    summary_text = Column(Text, nullable=False)
    retention_expires_at = Column(DateTime(timezone=True), nullable=True)
    created_at = Column(DateTime(timezone=True), default=utc_now, nullable=False, index=True)
    updated_at = Column(DateTime(timezone=True), default=utc_now, onupdate=utc_now, nullable=False)

    user = relationship("User", back_populates="medical_reports")
    lab_values = relationship("ExtractedLabValue", back_populates="report", cascade="all, delete-orphan")


class ExtractedLabValue(Base):
    __tablename__ = "extracted_lab_values"

    id = Column(Integer, primary_key=True, index=True)
    report_id = Column(Integer, ForeignKey("medical_reports.id", ondelete="CASCADE"), nullable=False, index=True)
    test_name = Column(String(120), nullable=False, index=True)
    measured_value = Column(String(60), nullable=False)
    numeric_value = Column(Float, nullable=True)
    unit = Column(String(40), nullable=True)
    reference_range = Column(String(80), nullable=True)
    status_indicator = Column(String(40), nullable=False, default="Requires Interpretation")
    explanation = Column(Text, nullable=False)
    user_verified = Column(Boolean, default=False, nullable=False)
    created_at = Column(DateTime(timezone=True), default=utc_now, nullable=False)
    updated_at = Column(DateTime(timezone=True), default=utc_now, onupdate=utc_now, nullable=False)

    report = relationship("MedicalReport", back_populates="lab_values")


class HealthAssessmentResult(Base):
    __tablename__ = "health_assessment_results"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    symptom_assessment_id = Column(Integer, ForeignKey("symptom_assessments.id", ondelete="SET NULL"), nullable=True)
    medical_report_id = Column(Integer, ForeignKey("medical_reports.id", ondelete="SET NULL"), nullable=True)
    preliminary_summary = Column(Text, nullable=False)
    potential_concerns_json = Column(Text, nullable=False, default="[]")
    inconsistencies_json = Column(Text, nullable=False, default="[]")
    missing_info_json = Column(Text, nullable=False, default="[]")
    safety_recommendations_json = Column(Text, nullable=False, default="[]")
    is_emergency = Column(Boolean, default=False, nullable=False)
    created_at = Column(DateTime(timezone=True), default=utc_now, nullable=False, index=True)
    updated_at = Column(DateTime(timezone=True), default=utc_now, onupdate=utc_now, nullable=False)

    user = relationship("User", back_populates="combined_assessments")


class ChatMessage(Base):
    __tablename__ = "chat_messages"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    sender = Column(String(20), nullable=False)  # "user" or "assistant"
    message = Column(Text, nullable=False)
    is_emergency = Column(Boolean, default=False, nullable=False)
    mode = Column(String(30), default="rule_fallback", nullable=False)
    created_at = Column(DateTime(timezone=True), default=utc_now, nullable=False, index=True)
    updated_at = Column(DateTime(timezone=True), default=utc_now, onupdate=utc_now, nullable=False)

    user = relationship("User", back_populates="chat_messages")


class UserConsent(Base):
    __tablename__ = "user_consents"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    consent_type = Column(String(60), nullable=False)  # e.g., "health_data_storage", "ai_context_sharing"
    granted = Column(Boolean, default=True, nullable=False)
    consent_version = Column(String(20), default="1.0", nullable=False)
    created_at = Column(DateTime(timezone=True), default=utc_now, nullable=False)
    updated_at = Column(DateTime(timezone=True), default=utc_now, onupdate=utc_now, nullable=False)

    user = relationship("User", back_populates="consents")
