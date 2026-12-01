"""
backend/app/ai/symptom_processor.py
-----------------------------------
Symptom preprocessing and normalization module:
- Lowercases text and strips extra whitespace
- Maps common synonyms and patient-friendly terms to canonical symptom IDs
- Extracts symptoms from free-text descriptions
- Identifies missing clinical context (age, duration, severity)
"""

import re
from typing import Dict, List, Optional, Tuple

SYMPTOM_CATALOG: List[Dict[str, str]] = [
    {"id": "fever", "label": "Fever", "category": "General", "description": "Elevated body temperature above normal (~37.5°C / 99.5°F)."},
    {"id": "high_fever", "label": "High Persistent Fever", "category": "General", "description": "Fever above 38.9°C (102°F) or lasting more than 2 days."},
    {"id": "chills", "label": "Chills & Shivering", "category": "General", "description": "Feeling cold with involuntary shivering."},
    {"id": "fatigue", "label": "Fatigue / Weakness", "category": "General", "description": "Unusual tiredness or lack of energy."},
    {"id": "body_pain", "label": "Body Pain / Muscle Aches", "category": "General", "description": "Generalized aching in muscles or joints."},
    {"id": "dizziness", "label": "Dizziness / Lightheadedness", "category": "General", "description": "Feeling unsteady, faint, or lightheaded."},
    {"id": "excessive_thirst", "label": "Excessive Thirst", "category": "General", "description": "Dry mouth and persistent need to drink fluids."},

    {"id": "cough", "label": "Cough", "category": "Respiratory", "description": "Dry or productive coughing."},
    {"id": "sore_throat", "label": "Sore Throat", "category": "Respiratory", "description": "Pain, scratchiness, or irritation in the throat."},
    {"id": "runny_nose", "label": "Runny or Blocked Nose", "category": "Respiratory", "description": "Nasal congestion or watery nasal discharge."},
    {"id": "sneezing", "label": "Frequent Sneezing", "category": "Respiratory", "description": "Repeated sneezing episodes."},
    {"id": "wheezing", "label": "Wheezing", "category": "Respiratory", "description": "High-pitched whistling sound while breathing."},
    {"id": "chest_tightness", "label": "Chest Tightness", "category": "Respiratory", "description": "Mild tightness or heaviness in the chest."},
    {"id": "breathing_difficulty", "label": "Breathing Difficulty", "category": "Emergency", "description": "Shortness of breath or trouble catching breath."},

    {"id": "nausea", "label": "Nausea", "category": "Digestive", "description": "Queasy stomach or feeling like vomiting."},
    {"id": "vomiting", "label": "Vomiting", "category": "Digestive", "description": "Forceful emptying of stomach contents."},
    {"id": "diarrhea", "label": "Diarrhea", "category": "Digestive", "description": "Frequent loose or watery stools."},
    {"id": "abdominal_pain", "label": "Abdominal Pain / Cramps", "category": "Digestive", "description": "Discomfort or cramping in the stomach area."},
    {"id": "heartburn", "label": "Heartburn / Acidity", "category": "Digestive", "description": "Burning sensation behind the breastbone after eating."},
    {"id": "bloating", "label": "Bloating / Indigestion", "category": "Digestive", "description": "Feeling overly full or gassy in the upper abdomen."},

    {"id": "headache", "label": "Headache", "category": "Neurological", "description": "Pain or pressure in the head."},
    {"id": "throbbing_headache", "label": "One-Sided Throbbing Headache", "category": "Neurological", "description": "Pulsing pain typically on one side of the head."},
    {"id": "light_sensitivity", "label": "Sensitivity to Light / Sound", "category": "Neurological", "description": "Discomfort from bright lights or loud noises."},
    {"id": "neck_stiffness", "label": "Neck Stiffness", "category": "Neurological", "description": "Stiffness or tension when moving the neck."},

    {"id": "itchy_eyes", "label": "Itchy or Watery Eyes", "category": "Eyes & Skin", "description": "Irritated, watery, or itchy eyes."},
    {"id": "red_eyes", "label": "Red Eyes", "category": "Eyes & Skin", "description": "Redness in the white part of the eye."},
    {"id": "skin_rash", "label": "Skin Rash", "category": "Eyes & Skin", "description": "Red patches, bumps, or skin irritation."},
    {"id": "skin_itching", "label": "Skin Itching", "category": "Eyes & Skin", "description": "Persistent urge to scratch the skin."},
    {"id": "burning_urination", "label": "Burning Urination", "category": "Urinary", "description": "Stinging or burning discomfort while urinating."},
    {"id": "frequent_urination", "label": "Frequent Urination", "category": "Urinary", "description": "Needing to urinate more often than usual."},

    {"id": "severe_chest_pain", "label": "Severe Chest Pain", "category": "Emergency", "description": "Crushing, squeezing, or severe pain in the chest."},
    {"id": "loss_of_consciousness", "label": "Loss of Consciousness / Fainting", "category": "Emergency", "description": "Passing out or unresponsiveness."},
    {"id": "stroke_signs", "label": "Sudden Weakness / Slurred Speech", "category": "Emergency", "description": "Face drooping, arm weakness, or difficulty speaking."},
    {"id": "severe_bleeding", "label": "Severe Uncontrolled Bleeding", "category": "Emergency", "description": "Heavy bleeding that does not stop with pressure."},
]

SYMPTOM_IDS: List[str] = [item["id"] for item in SYMPTOM_CATALOG]
SYMPTOM_MAP: Dict[str, Dict[str, str]] = {item["id"]: item for item in SYMPTOM_CATALOG}

SYNONYM_MAP: Dict[str, str] = {
    "fever": "fever",
    "temperature": "fever",
    "pyrexia": "fever",
    "high fever": "high_fever",
    "high persistent fever": "high_fever",
    "chills": "chills",
    "shivering": "chills",
    "fatigue": "fatigue",
    "tiredness": "fatigue",
    "weakness": "fatigue",
    "exhaustion": "fatigue",
    "body pain": "body_pain",
    "body aches": "body_pain",
    "muscle aches": "body_pain",
    "muscle pain": "body_pain",
    "dizziness": "dizziness",
    "lightheaded": "dizziness",
    "lightheadedness": "dizziness",
    "vertigo": "dizziness",
    "thirst": "excessive_thirst",
    "excessive thirst": "excessive_thirst",
    "dry mouth": "excessive_thirst",
    "cough": "cough",
    "dry cough": "cough",
    "wet cough": "cough",
    "sore throat": "sore_throat",
    "throat pain": "sore_throat",
    "runny nose": "runny_nose",
    "blocked nose": "runny_nose",
    "stuffy nose": "runny_nose",
    "nasal congestion": "runny_nose",
    "sneezing": "sneezing",
    "wheezing": "wheezing",
    "chest tightness": "chest_tightness",
    "breathing difficulty": "breathing_difficulty",
    "difficulty breathing": "breathing_difficulty",
    "shortness of breath": "breathing_difficulty",
    "breathlessness": "breathing_difficulty",
    "trouble breathing": "breathing_difficulty",
    "nausea": "nausea",
    "vomiting": "vomiting",
    "throwing up": "vomiting",
    "diarrhea": "diarrhea",
    "loose motion": "diarrhea",
    "loose stools": "diarrhea",
    "abdominal pain": "abdominal_pain",
    "stomach pain": "abdominal_pain",
    "stomach ache": "abdominal_pain",
    "cramps": "abdominal_pain",
    "heartburn": "heartburn",
    "acidity": "heartburn",
    "acid reflux": "heartburn",
    "bloating": "bloating",
    "indigestion": "bloating",
    "headache": "headache",
    "head pain": "headache",
    "throbbing headache": "throbbing_headache",
    "migraine": "throbbing_headache",
    "light sensitivity": "light_sensitivity",
    "photophobia": "light_sensitivity",
    "neck stiffness": "neck_stiffness",
    "stiff neck": "neck_stiffness",
    "itchy eyes": "itchy_eyes",
    "watery eyes": "itchy_eyes",
    "red eyes": "red_eyes",
    "pink eye": "red_eyes",
    "skin rash": "skin_rash",
    "rash": "skin_rash",
    "skin itching": "skin_itching",
    "itching": "skin_itching",
    "burning urination": "burning_urination",
    "painful urination": "burning_urination",
    "frequent urination": "frequent_urination",
    "chest pain": "severe_chest_pain",
    "severe chest pain": "severe_chest_pain",
    "fainting": "loss_of_consciousness",
    "loss of consciousness": "loss_of_consciousness",
    "passed out": "loss_of_consciousness",
    "unconscious": "loss_of_consciousness",
    "slurred speech": "stroke_signs",
    "sudden weakness": "stroke_signs",
    "stroke": "stroke_signs",
    "severe bleeding": "severe_bleeding",
    "uncontrolled bleeding": "severe_bleeding",
}


def clean_text(raw: str) -> str:
    """Lowercase and normalize whitespace."""
    return re.sub(r"\s+", " ", (raw or "").strip().lower())


def normalize_symptom_term(term: str) -> Optional[str]:
    """Map a raw symptom ID or natural-language label to a canonical symptom ID."""
    cleaned = clean_text(term).replace("_", " ")
    if not cleaned:
        return None
    underscored = cleaned.replace(" ", "_")
    if underscored in SYMPTOM_MAP:
        return underscored
    if cleaned in SYNONYM_MAP:
        return SYNONYM_MAP[cleaned]
    for phrase, canonical in SYNONYM_MAP.items():
        if phrase in cleaned:
            return canonical
    return None


def preprocess_symptoms(
    main_symptom: str,
    additional_symptoms: List[str],
    additional_notes: Optional[str] = None,
    age: Optional[int] = None,
    duration: Optional[str] = None,
    severity: Optional[str] = None,
) -> Tuple[List[str], List[str], List[str]]:
    """
    Normalize all submitted symptoms and detect missing clinical context.
    Returns: (normalized_ids, display_labels, missing_information_list)
    """
    normalized: List[str] = []
    seen = set()

    raw_items = [main_symptom] + list(additional_symptoms or [])
    for item in raw_items:
        canonical = normalize_symptom_term(item)
        if canonical and canonical not in seen:
            seen.add(canonical)
            normalized.append(canonical)

    # Also scan free-text notes for known symptom terms
    notes_clean = clean_text(additional_notes or "")
    if notes_clean:
        for phrase, canonical in SYNONYM_MAP.items():
            if phrase in notes_clean and canonical not in seen:
                seen.add(canonical)
                normalized.append(canonical)

    labels = [SYMPTOM_MAP[s]["label"] for s in normalized if s in SYMPTOM_MAP]

    missing_info: List[str] = []
    if age is None:
        missing_info.append("Patient age was not provided; age helps clinicians interpret risk.")
    if not duration or not duration.strip():
        missing_info.append("Symptom duration was not specified.")
    if not severity or not severity.strip():
        missing_info.append("Symptom severity was not specified.")
    if len(normalized) < 2:
        missing_info.append("Only one primary symptom was provided; additional context improves educational guidance.")

    return normalized, labels, missing_info
