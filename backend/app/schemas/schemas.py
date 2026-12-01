"""
backend/app/schemas/schemas.py
------------------------------
Pydantic v2 schemas for request validation and structured API responses.
"""

from datetime import datetime
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, Field, field_validator


# ---------------------------------------------------------------------------
# Authentication & User Schemas
# ---------------------------------------------------------------------------

class RegisterRequest(BaseModel):
    full_name: str = Field(..., min_length=2, max_length=120)
    email: str = Field(..., min_length=5, max_length=255)
    phone: Optional[str] = Field(default=None, max_length=30)
    age: int = Field(..., ge=1, le=120)
    gender: Optional[str] = Field(default=None, max_length=30)
    password: str = Field(..., min_length=8, max_length=128)
    confirm_password: str = Field(..., min_length=8, max_length=128)
    consent_accepted: bool = Field(...)

    @field_validator("email")
    @classmethod
    def validate_email(cls, v: str) -> str:
        cleaned = v.strip().lower()
        if "@" not in cleaned or "." not in cleaned.split("@")[-1]:
            raise ValueError("Please enter a valid email address.")
        return cleaned

    @field_validator("consent_accepted")
    @classmethod
    def must_accept_consent(cls, v: bool) -> bool:
        if not v:
            raise ValueError("Explicit consent is required before storing health information.")
        return v


class LoginRequest(BaseModel):
    email: str = Field(..., min_length=5, max_length=255)
    password: str = Field(..., min_length=1, max_length=128)


class ForgotPasswordRequest(BaseModel):
    email: str = Field(..., min_length=5, max_length=255)


class ChangePasswordRequest(BaseModel):
    current_password: str = Field(..., min_length=1)
    new_password: str = Field(..., min_length=8, max_length=128)
    confirm_password: str = Field(..., min_length=8, max_length=128)


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: Dict[str, Any]


# ---------------------------------------------------------------------------
# Patient Profile & Consent Schemas
# ---------------------------------------------------------------------------

class PatientProfileUpdate(BaseModel):
    full_name: Optional[str] = Field(default=None, min_length=2, max_length=120)
    phone: Optional[str] = Field(default=None, max_length=30)
    age: Optional[int] = Field(default=None, ge=1, le=120)
    gender: Optional[str] = Field(default=None, max_length=30)
    blood_group: Optional[str] = Field(default=None, max_length=15)
    known_conditions: Optional[str] = Field(default=None, max_length=1000)
    allergies: Optional[str] = Field(default=None, max_length=1000)
    emergency_contact: Optional[str] = Field(default=None, max_length=120)


class ConsentUpdateRequest(BaseModel):
    health_data_storage: bool = True
    ai_context_sharing: bool = True


# ---------------------------------------------------------------------------
# Symptom Analysis Schemas
# ---------------------------------------------------------------------------

class SymptomAnalyzeRequest(BaseModel):
    main_symptom: str = Field(..., min_length=2, max_length=120)
    additional_symptoms: List[str] = Field(default_factory=list)
    duration: str = Field(default="1-3 days", max_length=60)
    severity: str = Field(default="Moderate", max_length=30)
    age: Optional[int] = Field(default=None, ge=1, le=120)
    medical_history: Optional[str] = Field(default=None, max_length=1000)
    additional_notes: Optional[str] = Field(default=None, max_length=1500)


# ---------------------------------------------------------------------------
# Medical Report & Lab Value Schemas
# ---------------------------------------------------------------------------

class LabValueCorrectionItem(BaseModel):
    id: Optional[int] = None
    test_name: str = Field(..., min_length=1, max_length=120)
    measured_value: str = Field(..., min_length=1, max_length=60)
    unit: Optional[str] = Field(default="", max_length=40)
    reference_range: Optional[str] = Field(default="", max_length=80)
    status_indicator: Optional[str] = Field(default="Requires Interpretation", max_length=40)


class ReportReviewUpdateRequest(BaseModel):
    report_category: Optional[str] = Field(default=None, max_length=80)
    lab_values: List[LabValueCorrectionItem]


# ---------------------------------------------------------------------------
# Combined Assessment Schemas
# ---------------------------------------------------------------------------

class CombinedAssessmentRequest(BaseModel):
    symptom_assessment_id: Optional[int] = None
    medical_report_id: Optional[int] = None
    main_symptom: Optional[str] = Field(default=None, max_length=120)
    additional_symptoms: List[str] = Field(default_factory=list)
    duration: Optional[str] = Field(default="1-3 days", max_length=60)
    severity: Optional[str] = Field(default="Moderate", max_length=30)
    additional_notes: Optional[str] = Field(default=None, max_length=1500)


# ---------------------------------------------------------------------------
# Chatbot Schemas
# ---------------------------------------------------------------------------

class ChatMessageRequest(BaseModel):
    message: str = Field(..., min_length=1, max_length=2000)
    include_context: bool = True
    consent_confirmed: bool = True
