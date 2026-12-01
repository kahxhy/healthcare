"""
backend/app/ai/safety_triage.py
-------------------------------
Mandatory safety-first emergency triage layer.
Detects red-flag symptoms and free-text emergency phrases BEFORE routine ML analysis.
"""

from typing import Dict, List

from backend.app.ai.symptom_processor import clean_text

RED_FLAG_SYMPTOMS: Dict[str, str] = {
    "severe_chest_pain": "Severe chest pain or pressure may indicate a life-threatening cardiac or pulmonary emergency.",
    "breathing_difficulty": "Difficulty breathing or severe shortness of breath requires immediate emergency evaluation.",
    "loss_of_consciousness": "Fainting or loss of consciousness requires urgent in-person medical assessment.",
    "stroke_signs": "Sudden weakness, numbness, facial drooping, or slurred speech are potential signs of stroke.",
    "severe_bleeding": "Severe or uncontrolled bleeding requires immediate emergency intervention.",
}

RED_FLAG_PHRASES: Dict[str, str] = {
    "chest pain": "Reported chest pain or chest pressure.",
    "cannot breathe": "Reported inability to breathe.",
    "can't breathe": "Reported inability to breathe.",
    "severe difficulty breathing": "Reported severe difficulty breathing.",
    "breathing difficulty": "Reported breathing difficulty.",
    "shortness of breath": "Reported shortness of breath.",
    "unconscious": "Reported loss of consciousness.",
    "passed out": "Reported fainting or passing out.",
    "fainted": "Reported fainting.",
    "stroke": "Reported possible signs of stroke.",
    "slurred speech": "Reported slurred speech.",
    "face drooping": "Reported facial drooping.",
    "uncontrolled bleeding": "Reported uncontrolled bleeding.",
    "severe bleeding": "Reported severe bleeding.",
    "coughing blood": "Reported coughing up blood.",
    "vomiting blood": "Reported vomiting blood.",
    "suicidal": "Reported thoughts of self-harm or crisis.",
    "kill myself": "Reported thoughts of self-harm or crisis.",
}


def evaluate_emergency_triage(
    normalized_symptoms: List[str],
    free_text: str = "",
) -> Dict[str, object]:
    """
    Evaluate whether red-flag emergency criteria are present.
    When True, routine symptom analysis should stop and emergency guidance must be shown.
    """
    reasons: List[str] = []
    sym_set = set(normalized_symptoms)

    for sym_id, reason in RED_FLAG_SYMPTOMS.items():
        if sym_id in sym_set:
            reasons.append(reason)

    if "high_fever" in sym_set and "neck_stiffness" in sym_set:
        reasons.append("High persistent fever combined with neck stiffness requires urgent emergency evaluation.")

    cleaned_text = clean_text(free_text)
    if cleaned_text:
        for phrase, reason in RED_FLAG_PHRASES.items():
            if phrase in cleaned_text and reason not in reasons:
                reasons.append(reason)

    is_emergency = len(reasons) > 0
    warning_message = (
        "EMERGENCY WARNING: Potential red-flag symptoms detected. Stop waiting for AI analysis "
        "and contact emergency services immediately (dial 112 in India, 911 in the US, or visit "
        "the nearest emergency department)."
        if is_emergency
        else ""
    )

    return {
        "is_emergency": is_emergency,
        "reasons": reasons,
        "warning_message": warning_message,
        "emergency_numbers": {"India": "112", "Ambulance_India": "108", "US": "911"},
    }
