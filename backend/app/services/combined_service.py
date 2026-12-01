"""
backend/app/services/combined_service.py
----------------------------------------
Combines symptom assessment data and extracted medical report values into an
understandable preliminary health summary without claiming higher diagnostic certainty.
"""

from typing import Any, Dict, List, Optional

from backend.app.core.config import MEDICAL_DISCLAIMER


def generate_combined_assessment(
    symptoms_data: Optional[Dict[str, Any]],
    report_data: Optional[Dict[str, Any]],
) -> Dict[str, Any]:
    """
    Combine symptom analysis and medical report findings:
    1. Check for emergency flags
    2. Identify potential concerns (abnormal lab values, severe symptoms)
    3. Flag inconsistencies or missing information
    4. Generate understandable preliminary summary & safety recommendations
    """
    potential_concerns: List[str] = []
    inconsistencies: List[str] = []
    missing_info: List[str] = []
    safety_recommendations: List[str] = [
        "Discuss both your symptoms and printed laboratory report together with a qualified physician.",
        "Do not start, stop, or adjust any medication based on preliminary AI summaries.",
    ]

    is_emergency = False

    if symptoms_data:
        if symptoms_data.get("is_emergency"):
            is_emergency = True
            potential_concerns.extend(symptoms_data.get("emergency_reasons", []))
            safety_recommendations.insert(
                0,
                "URGENT: Red-flag symptoms were reported. Seek immediate emergency care (112 in India).",
            )
        if symptoms_data.get("severity") == "Severe":
            potential_concerns.append(
                f"Symptoms were rated as Severe ({symptoms_data.get('main_symptom')})."
            )
        missing_info.extend(symptoms_data.get("missing_info", []))
    else:
        missing_info.append("No recent symptom assessment was included in this combined review.")

    lab_values: List[Dict[str, Any]] = []
    if report_data:
        lab_values = report_data.get("lab_values", [])
        if not lab_values:
            missing_info.append("No structured laboratory values were extracted from the selected report.")
        else:
            abnormal = [
                lv for lv in lab_values
                if lv.get("status_indicator") in {"Above Printed Range", "Below Printed Range"}
            ]
            unranged = [
                lv for lv in lab_values
                if lv.get("status_indicator") == "Requires Interpretation"
            ]
            for lv in abnormal:
                potential_concerns.append(
                    f"{lv['test_name']}: {lv['measured_value']} {lv.get('unit') or ''} ({lv['status_indicator']})."
                )
            if unranged:
                missing_info.append(
                    f"{len(unranged)} laboratory value(s) lacked a printed reference range and require clinician interpretation."
                )
    else:
        missing_info.append("No medical laboratory report was included in this combined review.")

    # Check simple clinical context consistency
    if symptoms_data and report_data and lab_values:
        norm_syms = set(symptoms_data.get("normalized_symptoms", []))
        lab_names = " ".join(lv["test_name"].lower() for lv in lab_values)
        if "fever" in norm_syms and "wbc" not in lab_names and "white blood" not in lab_names:
            inconsistencies.append(
                "Fever was reported, but the attached report does not include a White Blood Cell (WBC) count."
            )
        if "dizziness" in norm_syms and "hemoglobin" not in lab_names and "glucose" not in lab_names:
            inconsistencies.append(
                "Dizziness was reported, though hemoglobin or blood glucose values were not present in the attached report."
            )

    parts: List[str] = []
    if symptoms_data:
        parts.append(
            f"Symptom context: {symptoms_data.get('main_symptom')} "
            f"(Severity: {symptoms_data.get('severity')}, Duration: {symptoms_data.get('duration')})."
        )
    if report_data:
        parts.append(
            f"Report context: {report_data.get('original_filename')} "
            f"with {len(lab_values)} extracted test value(s)."
        )

    parts.append(
        "Important Note: Combining symptoms with laboratory values provides organized context "
        "for your doctor visit, but does NOT guarantee diagnostic accuracy or replace clinical evaluation."
    )

    return {
        "preliminary_summary": " ".join(parts),
        "potential_concerns": potential_concerns,
        "inconsistencies": inconsistencies,
        "missing_info": list(dict.fromkeys(missing_info)),
        "safety_recommendations": safety_recommendations,
        "is_emergency": is_emergency,
        "disclaimer": MEDICAL_DISCLAIMER,
    }
