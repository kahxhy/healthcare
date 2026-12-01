"""
backend/app/api/routes.py
-------------------------
All REST API endpoints for HealthCare AI:
- Authentication & Account Management
- Patient Profile & Consent Management
- Symptom Analysis & History
- Medical Report Upload, OCR/PDF Parsing, Review & Deletion
- Combined Health Assessment
- AI Health Assistant Chatbot
- Dashboard Summary & Experimental ML Evaluation Metrics
"""

import json
import time
from collections import defaultdict
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional

from fastapi import APIRouter, Depends, File, Form, HTTPException, Request, UploadFile, status
from sqlalchemy.orm import Session

from backend.app.ai.ml_engine import analyze_symptom_associations, get_model_and_metrics
from backend.app.ai.safety_triage import evaluate_emergency_triage
from backend.app.ai.symptom_processor import SYMPTOM_CATALOG, preprocess_symptoms
from backend.app.core.config import MEDICAL_DISCLAIMER, REPORT_RETENTION_DAYS, UPLOAD_DIR
from backend.app.core.database import get_db
from backend.app.core.security import (
    create_access_token,
    get_current_user,
    hash_password,
    verify_password,
)
from backend.app.models.models import (
    ChatMessage,
    ExtractedLabValue,
    HealthAssessmentResult,
    MedicalReport,
    PatientProfile,
    SymptomAssessment,
    User,
    UserConsent,
)
from backend.app.schemas.schemas import (
    ChangePasswordRequest,
    ChatMessageRequest,
    CombinedAssessmentRequest,
    ConsentUpdateRequest,
    ForgotPasswordRequest,
    LoginRequest,
    PatientProfileUpdate,
    RegisterRequest,
    ReportReviewUpdateRequest,
    SymptomAnalyzeRequest,
    TokenResponse,
)
from backend.app.services.chatbot_service import generate_chat_reply
from backend.app.services.combined_service import generate_combined_assessment
from backend.app.services.report_parser import (
    build_report_summary,
    delete_stored_file,
    extract_text_from_report,
    parse_lab_values_from_text,
    validate_and_save_upload,
)

router = APIRouter(prefix="/api")

# Simple in-memory sliding-window rate limiter for sensitive endpoints
_RATE_BUCKETS: Dict[str, List[float]] = defaultdict(list)


def rate_limit(key_prefix: str, max_calls: int = 30, window_seconds: int = 60):
    """Lightweight rate limiter dependency."""
    def _checker(request: Request):
        client_ip = request.client.host if request.client else "unknown"
        bucket_key = f"{key_prefix}:{client_ip}"
        now = time.time()
        _RATE_BUCKETS[bucket_key] = [t for t in _RATE_BUCKETS[bucket_key] if now - t < window_seconds]
        if len(_RATE_BUCKETS[bucket_key]) >= max_calls:
            raise HTTPException(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                detail="Too many requests. Please wait a moment and try again.",
            )
        _RATE_BUCKETS[bucket_key].append(now)
    return _checker


def _serialize_user(user: User) -> Dict[str, Any]:
    profile = user.profile
    return {
        "id": user.id,
        "full_name": user.full_name,
        "email": user.email,
        "role": user.role,
        "phone": profile.phone if profile else None,
        "age": profile.age if profile else None,
        "gender": profile.gender if profile else None,
        "blood_group": profile.blood_group if profile else None,
        "known_conditions": profile.known_conditions if profile else None,
        "allergies": profile.allergies if profile else None,
        "emergency_contact": profile.emergency_contact if profile else None,
        "created_at": user.created_at.isoformat() if user.created_at else None,
    }


def _serialize_symptom(item: SymptomAssessment) -> Dict[str, Any]:
    return {
        "id": item.id,
        "main_symptom": item.main_symptom,
        "additional_symptoms": json.loads(item.additional_symptoms_json),
        "normalized_symptoms": json.loads(item.normalized_symptoms_json),
        "duration": item.duration,
        "severity": item.severity,
        "age_at_assessment": item.age_at_assessment,
        "medical_history_note": item.medical_history_note,
        "additional_notes": item.additional_notes,
        "is_emergency": item.is_emergency,
        "emergency_reasons": json.loads(item.emergency_reasons_json),
        "associations": json.loads(item.associations_json),
        "precautions": json.loads(item.precautions_json),
        "missing_info": json.loads(item.missing_info_json),
        "recommended_next_step": item.recommended_next_step,
        "model_version": item.model_version,
        "created_at": item.created_at.isoformat() if item.created_at else None,
    }


def _serialize_report(report: MedicalReport) -> Dict[str, Any]:
    return {
        "id": report.id,
        "original_filename": report.original_filename,
        "file_type": report.file_type,
        "file_size_bytes": report.file_size_bytes,
        "report_category": report.report_category,
        "extraction_method": report.extraction_method,
        "raw_text_excerpt": report.raw_text_excerpt,
        "summary_text": report.summary_text,
        "retention_expires_at": report.retention_expires_at.isoformat() if report.retention_expires_at else None,
        "created_at": report.created_at.isoformat() if report.created_at else None,
        "lab_values": [
            {
                "id": lv.id,
                "test_name": lv.test_name,
                "measured_value": lv.measured_value,
                "numeric_value": lv.numeric_value,
                "unit": lv.unit,
                "reference_range": lv.reference_range,
                "status_indicator": lv.status_indicator,
                "explanation": lv.explanation,
                "user_verified": lv.user_verified,
            }
            for lv in report.lab_values
        ],
    }


# ---------------------------------------------------------------------------
# Health Check
# ---------------------------------------------------------------------------

@router.get("/health")
def health_check():
    return {
        "status": "ok",
        "service": "HealthCare AI API",
        "disclaimer": MEDICAL_DISCLAIMER,
    }


# ---------------------------------------------------------------------------
# Authentication Endpoints
# ---------------------------------------------------------------------------

@router.post("/auth/register", response_model=TokenResponse, status_code=status.HTTP_201_CREATED)
def register_user(
    payload: RegisterRequest,
    db: Session = Depends(get_db),
    _: None = Depends(rate_limit("auth_register", max_calls=15, window_seconds=60)),
):
    if payload.password != payload.confirm_password:
        raise HTTPException(status_code=400, detail="Passwords do not match.")

    existing = db.query(User).filter(User.email == payload.email).first()
    if existing:
        raise HTTPException(status_code=409, detail="An account with this email already exists.")

    user = User(
        full_name=payload.full_name.strip(),
        email=payload.email,
        password_hash=hash_password(payload.password),
        role="patient",
    )
    db.add(user)
    db.flush()

    profile = PatientProfile(
        user_id=user.id,
        phone=payload.phone,
        age=payload.age,
        gender=payload.gender,
    )
    consent = UserConsent(
        user_id=user.id,
        consent_type="health_data_storage",
        granted=payload.consent_accepted,
    )
    ai_consent = UserConsent(
        user_id=user.id,
        consent_type="ai_context_sharing",
        granted=True,
    )
    db.add_all([profile, consent, ai_consent])
    db.commit()
    db.refresh(user)

    token = create_access_token(user.id, user.email)
    return {"access_token": token, "token_type": "bearer", "user": _serialize_user(user)}


@router.post("/auth/login", response_model=TokenResponse)
def login_user(
    payload: LoginRequest,
    db: Session = Depends(get_db),
    _: None = Depends(rate_limit("auth_login", max_calls=20, window_seconds=60)),
):
    user = db.query(User).filter(User.email == payload.email.strip().lower()).first()
    if not user or not verify_password(payload.password, user.password_hash):
        raise HTTPException(status_code=401, detail="Invalid email or password.")

    token = create_access_token(user.id, user.email)
    return {"access_token": token, "token_type": "bearer", "user": _serialize_user(user)}


@router.post("/auth/forgot-password")
def forgot_password(payload: ForgotPasswordRequest):
    # Generic non-enumerating response for security
    return {
        "message": (
            f"If an account exists for {payload.email.strip().lower()}, "
            "password recovery instructions have been prepared. In this local academic demo, "
            "please use Change Password from Profile Settings when signed in."
        )
    }


@router.put("/auth/change-password")
def change_password(
    payload: ChangePasswordRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if payload.new_password != payload.confirm_password:
        raise HTTPException(status_code=400, detail="New passwords do not match.")
    if not verify_password(payload.current_password, current_user.password_hash):
        raise HTTPException(status_code=400, detail="Current password is incorrect.")

    current_user.password_hash = hash_password(payload.new_password)
    db.commit()
    return {"message": "Password updated successfully."}


@router.get("/auth/me")
def get_me(current_user: User = Depends(get_current_user)):
    return {"user": _serialize_user(current_user)}


# ---------------------------------------------------------------------------
# Patient Profile & Consent Endpoints
# ---------------------------------------------------------------------------

@router.get("/patient/profile")
def get_patient_profile(current_user: User = Depends(get_current_user)):
    return {"profile": _serialize_user(current_user)}


@router.put("/patient/profile")
def update_patient_profile(
    payload: PatientProfileUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if payload.full_name is not None:
        current_user.full_name = payload.full_name.strip()

    profile = current_user.profile
    if profile is None:
        profile = PatientProfile(user_id=current_user.id)
        db.add(profile)

    for field in ["phone", "age", "gender", "blood_group", "known_conditions", "allergies", "emergency_contact"]:
        val = getattr(payload, field)
        if val is not None:
            setattr(profile, field, val)

    db.commit()
    db.refresh(current_user)
    return {"message": "Profile updated successfully.", "profile": _serialize_user(current_user)}


@router.get("/patient/consents")
def get_consents(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    rows = db.query(UserConsent).filter(UserConsent.user_id == current_user.id).all()
    consent_map = {row.consent_type: row.granted for row in rows}
    return {
        "health_data_storage": consent_map.get("health_data_storage", True),
        "ai_context_sharing": consent_map.get("ai_context_sharing", True),
        "retention_policy_days": REPORT_RETENTION_DAYS,
    }


@router.put("/patient/consents")
def update_consents(
    payload: ConsentUpdateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    for key, val in [
        ("health_data_storage", payload.health_data_storage),
        ("ai_context_sharing", payload.ai_context_sharing),
    ]:
        row = (
            db.query(UserConsent)
            .filter(UserConsent.user_id == current_user.id, UserConsent.consent_type == key)
            .first()
        )
        if row:
            row.granted = val
        else:
            db.add(UserConsent(user_id=current_user.id, consent_type=key, granted=val))
    db.commit()
    return {"message": "Privacy and consent preferences updated."}


@router.delete("/patient/account")
def delete_account(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    for report in current_user.medical_reports:
        delete_stored_file(report.stored_filename)
    db.delete(current_user)
    db.commit()
    return {"message": "Your account and all associated health records have been deleted."}


# ---------------------------------------------------------------------------
# Symptom Analysis Endpoints
# ---------------------------------------------------------------------------

@router.get("/symptoms/catalog")
def get_symptom_catalog():
    return {"symptoms": SYMPTOM_CATALOG}


@router.post("/symptoms/analyze")
def analyze_symptoms(
    payload: SymptomAnalyzeRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
    _: None = Depends(rate_limit("symptom_analyze", max_calls=30, window_seconds=60)),
):
    age = payload.age or (current_user.profile.age if current_user.profile else None)
    normalized, labels, missing_info = preprocess_symptoms(
        main_symptom=payload.main_symptom,
        additional_symptoms=payload.additional_symptoms,
        additional_notes=payload.additional_notes,
        age=age,
        duration=payload.duration,
        severity=payload.severity,
    )

    if not normalized:
        raise HTTPException(
            status_code=400,
            detail="Could not recognize any valid symptoms. Please select from the symptom list or describe them clearly.",
        )

    triage = evaluate_emergency_triage(normalized, free_text=payload.additional_notes or "")

    if triage["is_emergency"]:
        associations: List[Dict[str, Any]] = []
        precautions = [
            "Call emergency services immediately (112 in India / 911 in US) or go to the nearest emergency room.",
            "Do not drive yourself if experiencing chest pain, severe breathing difficulty, dizziness, or weakness.",
            "Do not wait for online or AI results before seeking emergency care.",
        ]
        recommended_next_step = "Seek immediate emergency medical care right now."
        model_version = "safety-triage-override"
    else:
        ml_result = analyze_symptom_associations(normalized)
        associations = ml_result["associations"]
        precautions = ml_result["general_precautions"]
        model_version = ml_result["model_version"]
        recommended_next_step = (
            "Monitor your symptoms, follow general self-care precautions, and consult a licensed healthcare "
            "professional for a proper clinical evaluation—especially if symptoms worsen or persist."
        )

    record = SymptomAssessment(
        user_id=current_user.id,
        main_symptom=payload.main_symptom.strip(),
        additional_symptoms_json=json.dumps(payload.additional_symptoms),
        normalized_symptoms_json=json.dumps(labels),
        duration=payload.duration,
        severity=payload.severity,
        age_at_assessment=age,
        medical_history_note=payload.medical_history,
        additional_notes=payload.additional_notes,
        is_emergency=bool(triage["is_emergency"]),
        emergency_reasons_json=json.dumps(triage["reasons"]),
        associations_json=json.dumps(associations),
        precautions_json=json.dumps(precautions),
        missing_info_json=json.dumps(missing_info),
        recommended_next_step=recommended_next_step,
        model_version=model_version,
    )
    db.add(record)
    db.commit()
    db.refresh(record)

    return {
        "assessment": _serialize_symptom(record),
        "emergency_alert": triage,
        "disclaimer": MEDICAL_DISCLAIMER,
    }


@router.get("/symptoms/history")
def get_symptom_history(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    rows = (
        db.query(SymptomAssessment)
        .filter(SymptomAssessment.user_id == current_user.id)
        .order_by(SymptomAssessment.id.desc())
        .all()
    )
    return {"history": [_serialize_symptom(r) for r in rows]}


@router.delete("/symptoms/history/{assessment_id}")
def delete_symptom_assessment(
    assessment_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    row = (
        db.query(SymptomAssessment)
        .filter(SymptomAssessment.id == assessment_id, SymptomAssessment.user_id == current_user.id)
        .first()
    )
    if not row:
        raise HTTPException(status_code=404, detail="Symptom assessment not found.")
    db.delete(row)
    db.commit()
    return {"message": "Symptom assessment deleted."}


# ---------------------------------------------------------------------------
# Medical Report Upload & Extraction Endpoints
# ---------------------------------------------------------------------------

@router.post("/reports/upload", status_code=status.HTTP_201_CREATED)
async def upload_medical_report(
    file: UploadFile = File(...),
    report_category: str = Form("General Laboratory Report"),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
    _: None = Depends(rate_limit("report_upload", max_calls=20, window_seconds=60)),
):
    file_bytes = await file.read()
    try:
        stored_filename, ext, size = validate_and_save_upload(
            file.filename or "report",
            file.content_type,
            file_bytes,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    saved_path = (UPLOAD_DIR / stored_filename).resolve()
    try:
        raw_text, extraction_method, warning_note = extract_text_from_report(saved_path, ext)
    except Exception as exc:
        delete_stored_file(stored_filename)
        raise HTTPException(status_code=400, detail=f"Could not process uploaded file: {exc}") from exc

    parsed_labs = parse_lab_values_from_text(raw_text)
    summary_text = build_report_summary(parsed_labs, extraction_method, warning_note)

    report = MedicalReport(
        user_id=current_user.id,
        original_filename=Path(file.filename or "report").name,
        stored_filename=stored_filename,
        file_type=ext.lstrip(".").upper(),
        file_size_bytes=size,
        report_category=report_category,
        extraction_method=extraction_method,
        raw_text_excerpt=raw_text[:2500] if raw_text else "",
        summary_text=summary_text,
        retention_expires_at=datetime.now(timezone.utc) + timedelta(days=REPORT_RETENTION_DAYS),
    )
    db.add(report)
    db.flush()

    for lv in parsed_labs:
        db.add(
            ExtractedLabValue(
                report_id=report.id,
                test_name=lv["test_name"],
                measured_value=lv["measured_value"],
                numeric_value=lv["numeric_value"],
                unit=lv["unit"],
                reference_range=lv["reference_range"],
                status_indicator=lv["status_indicator"],
                explanation=lv["explanation"],
            )
        )

    db.commit()
    db.refresh(report)
    return {
        "report": _serialize_report(report),
        "warning_note": warning_note,
        "disclaimer": MEDICAL_DISCLAIMER,
    }


@router.get("/reports")
def list_reports(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    rows = (
        db.query(MedicalReport)
        .filter(MedicalReport.user_id == current_user.id)
        .order_by(MedicalReport.id.desc())
        .all()
    )
    return {"reports": [_serialize_report(r) for r in rows]}


@router.get("/reports/{report_id}")
def get_report(
    report_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    report = (
        db.query(MedicalReport)
        .filter(MedicalReport.id == report_id, MedicalReport.user_id == current_user.id)
        .first()
    )
    if not report:
        raise HTTPException(status_code=404, detail="Medical report not found.")
    return {"report": _serialize_report(report), "disclaimer": MEDICAL_DISCLAIMER}


@router.put("/reports/{report_id}/review")
def review_and_correct_report(
    report_id: int,
    payload: ReportReviewUpdateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    report = (
        db.query(MedicalReport)
        .filter(MedicalReport.id == report_id, MedicalReport.user_id == current_user.id)
        .first()
    )
    if not report:
        raise HTTPException(status_code=404, detail="Medical report not found.")

    if payload.report_category:
        report.report_category = payload.report_category

    # Replace lab values with user-verified / corrected values
    db.query(ExtractedLabValue).filter(ExtractedLabValue.report_id == report.id).delete()
    for item in payload.lab_values:
        try:
            num_val = float(item.measured_value.replace(",", ""))
        except ValueError:
            num_val = None
        db.add(
            ExtractedLabValue(
                report_id=report.id,
                test_name=item.test_name.strip(),
                measured_value=item.measured_value.strip(),
                numeric_value=num_val,
                unit=(item.unit or "").strip(),
                reference_range=(item.reference_range or "").strip(),
                status_indicator=item.status_indicator or "Requires Interpretation",
                explanation="User-verified laboratory value. Please discuss interpretation with a qualified clinician.",
                user_verified=True,
            )
        )

    db.commit()
    db.refresh(report)
    return {"message": "Report values updated and verified.", "report": _serialize_report(report)}


@router.delete("/reports/{report_id}")
def delete_report(
    report_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    report = (
        db.query(MedicalReport)
        .filter(MedicalReport.id == report_id, MedicalReport.user_id == current_user.id)
        .first()
    )
    if not report:
        raise HTTPException(status_code=404, detail="Medical report not found.")

    delete_stored_file(report.stored_filename)
    db.delete(report)
    db.commit()
    return {"message": "Medical report and file deleted permanently."}


# ---------------------------------------------------------------------------
# Combined Health Assessment Endpoints
# ---------------------------------------------------------------------------

@router.post("/assessment/combined")
def create_combined_assessment(
    payload: CombinedAssessmentRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    symptom_dict: Optional[Dict[str, Any]] = None
    report_dict: Optional[Dict[str, Any]] = None

    if payload.symptom_assessment_id:
        sa = (
            db.query(SymptomAssessment)
            .filter(
                SymptomAssessment.id == payload.symptom_assessment_id,
                SymptomAssessment.user_id == current_user.id,
            )
            .first()
        )
        if not sa:
            raise HTTPException(status_code=404, detail="Referenced symptom assessment not found.")
        symptom_dict = _serialize_symptom(sa)
    elif payload.main_symptom:
        normalized, labels, missing_info = preprocess_symptoms(
            payload.main_symptom,
            payload.additional_symptoms,
            payload.additional_notes,
            age=current_user.profile.age if current_user.profile else None,
            duration=payload.duration,
            severity=payload.severity,
        )
        triage = evaluate_emergency_triage(normalized, free_text=payload.additional_notes or "")
        symptom_dict = {
            "main_symptom": payload.main_symptom,
            "normalized_symptoms": normalized,
            "duration": payload.duration,
            "severity": payload.severity,
            "is_emergency": triage["is_emergency"],
            "emergency_reasons": triage["reasons"],
            "missing_info": missing_info,
        }

    if payload.medical_report_id:
        rep = (
            db.query(MedicalReport)
            .filter(
                MedicalReport.id == payload.medical_report_id,
                MedicalReport.user_id == current_user.id,
            )
            .first()
        )
        if not rep:
            raise HTTPException(status_code=404, detail="Referenced medical report not found.")
        report_dict = _serialize_report(rep)

    if not symptom_dict and not report_dict:
        raise HTTPException(
            status_code=400,
            detail="Please provide symptoms or select a medical report to generate a combined assessment.",
        )

    combined = generate_combined_assessment(symptom_dict, report_dict)
    row = HealthAssessmentResult(
        user_id=current_user.id,
        symptom_assessment_id=payload.symptom_assessment_id,
        medical_report_id=payload.medical_report_id,
        preliminary_summary=combined["preliminary_summary"],
        potential_concerns_json=json.dumps(combined["potential_concerns"]),
        inconsistencies_json=json.dumps(combined["inconsistencies"]),
        missing_info_json=json.dumps(combined["missing_info"]),
        safety_recommendations_json=json.dumps(combined["safety_recommendations"]),
        is_emergency=bool(combined["is_emergency"]),
    )
    db.add(row)
    db.commit()
    db.refresh(row)

    return {
        "combined_assessment": {
            "id": row.id,
            "created_at": row.created_at.isoformat() if row.created_at else None,
            **combined,
        }
    }


@router.get("/assessment/history")
def get_combined_history(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    rows = (
        db.query(HealthAssessmentResult)
        .filter(HealthAssessmentResult.user_id == current_user.id)
        .order_by(HealthAssessmentResult.id.desc())
        .all()
    )
    return {
        "history": [
            {
                "id": r.id,
                "symptom_assessment_id": r.symptom_assessment_id,
                "medical_report_id": r.medical_report_id,
                "preliminary_summary": r.preliminary_summary,
                "potential_concerns": json.loads(r.potential_concerns_json),
                "inconsistencies": json.loads(r.inconsistencies_json),
                "missing_info": json.loads(r.missing_info_json),
                "safety_recommendations": json.loads(r.safety_recommendations_json),
                "is_emergency": r.is_emergency,
                "created_at": r.created_at.isoformat() if r.created_at else None,
            }
            for r in rows
        ]
    }


@router.delete("/assessment/history/{result_id}")
def delete_combined_history(
    result_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    row = (
        db.query(HealthAssessmentResult)
        .filter(HealthAssessmentResult.id == result_id, HealthAssessmentResult.user_id == current_user.id)
        .first()
    )
    if not row:
        raise HTTPException(status_code=404, detail="Combined assessment record not found.")
    db.delete(row)
    db.commit()
    return {"message": "Combined assessment deleted."}


# ---------------------------------------------------------------------------
# AI Health Assistant Chatbot Endpoints
# ---------------------------------------------------------------------------

@router.post("/chat/message")
async def send_chat_message(
    payload: ChatMessageRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    context_summary: Optional[str] = None
    if payload.include_context and payload.consent_confirmed:
        latest_sa = (
            db.query(SymptomAssessment)
            .filter(SymptomAssessment.user_id == current_user.id)
            .order_by(SymptomAssessment.id.desc())
            .first()
        )
        latest_rep = (
            db.query(MedicalReport)
            .filter(MedicalReport.user_id == current_user.id)
            .order_by(MedicalReport.id.desc())
            .first()
        )
        ctx_parts = []
        if latest_sa:
            ctx_parts.append(
                f"Latest symptom check: {latest_sa.main_symptom} ({latest_sa.severity}, {latest_sa.duration})"
            )
        if latest_rep:
            ctx_parts.append(
                f"Latest uploaded report: {latest_rep.original_filename} ({len(latest_rep.lab_values)} lab value(s))"
            )
        if ctx_parts:
            context_summary = "; ".join(ctx_parts)

    user_msg = ChatMessage(
        user_id=current_user.id,
        sender="user",
        message=payload.message.strip(),
        is_emergency=False,
        mode="user_input",
    )
    db.add(user_msg)

    reply_text, is_emergency, mode_used = await generate_chat_reply(
        payload.message.strip(),
        context_summary=context_summary,
    )

    bot_msg = ChatMessage(
        user_id=current_user.id,
        sender="assistant",
        message=reply_text,
        is_emergency=is_emergency,
        mode=mode_used,
    )
    db.add(bot_msg)
    db.commit()
    db.refresh(bot_msg)

    return {
        "reply": {
            "id": bot_msg.id,
            "sender": bot_msg.sender,
            "message": bot_msg.message,
            "is_emergency": bot_msg.is_emergency,
            "mode": bot_msg.mode,
            "created_at": bot_msg.created_at.isoformat() if bot_msg.created_at else None,
        }
    }


@router.get("/chat/history")
def get_chat_history(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    rows = (
        db.query(ChatMessage)
        .filter(ChatMessage.user_id == current_user.id)
        .order_by(ChatMessage.id.asc())
        .limit(100)
        .all()
    )
    return {
        "messages": [
            {
                "id": r.id,
                "sender": r.sender,
                "message": r.message,
                "is_emergency": r.is_emergency,
                "mode": r.mode,
                "created_at": r.created_at.isoformat() if r.created_at else None,
            }
            for r in rows
        ]
    }


@router.delete("/chat/history")
def clear_chat_history(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    db.query(ChatMessage).filter(ChatMessage.user_id == current_user.id).delete()
    db.commit()
    return {"message": "Chat history cleared."}


# ---------------------------------------------------------------------------
# Dashboard & Experimental ML Performance Endpoints
# ---------------------------------------------------------------------------

@router.get("/dashboard/summary")
def get_dashboard_summary(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    recent_symptoms = (
        db.query(SymptomAssessment)
        .filter(SymptomAssessment.user_id == current_user.id)
        .order_by(SymptomAssessment.id.desc())
        .limit(5)
        .all()
    )
    recent_reports = (
        db.query(MedicalReport)
        .filter(MedicalReport.user_id == current_user.id)
        .order_by(MedicalReport.id.desc())
        .limit(5)
        .all()
    )
    total_assessments = db.query(SymptomAssessment).filter(SymptomAssessment.user_id == current_user.id).count()
    total_reports = db.query(MedicalReport).filter(MedicalReport.user_id == current_user.id).count()
    total_combined = db.query(HealthAssessmentResult).filter(HealthAssessmentResult.user_id == current_user.id).count()
    emergency_count = (
        db.query(SymptomAssessment)
        .filter(SymptomAssessment.user_id == current_user.id, SymptomAssessment.is_emergency == True)
        .count()
    )

    return {
        "user": _serialize_user(current_user),
        "stats": {
            "total_assessments": total_assessments,
            "total_reports": total_reports,
            "total_combined": total_combined,
            "emergency_alerts": emergency_count,
        },
        "recent_assessments": [_serialize_symptom(s) for s in recent_symptoms],
        "recent_reports": [_serialize_report(r) for r in recent_reports],
        "disclaimer": MEDICAL_DISCLAIMER,
    }


@router.get("/ml/performance")
def get_ml_performance(current_user: User = Depends(get_current_user)):
    _, metrics = get_model_and_metrics()
    return {"evaluation": metrics}
