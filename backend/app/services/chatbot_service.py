"""
backend/app/services/chatbot_service.py
---------------------------------------
AI Health Assistant Chatbot service.
- Runs mandatory emergency triage first.
- Supports optional OpenAI-compatible LLM API via environment variable (OPENAI_API_KEY).
- Uses an honest, transparent rule-based healthcare assistant fallback when no API key
  is configured (never pretends a rule-based fallback is an LLM).
- Never pretends to be a doctor, never gives confirmed diagnoses, never prescribes medication.
"""

import json
from typing import Any, Dict, List, Optional, Tuple

import httpx

from backend.app.ai.safety_triage import evaluate_emergency_triage
from backend.app.core.config import MEDICAL_DISCLAIMER, OPENAI_API_KEY, OPENAI_MODEL

MEDICAL_TERM_GLOSSARY: Dict[str, str] = {
    "hemoglobin": "Hemoglobin (Hb) is a protein in red blood cells that carries oxygen from your lungs to the rest of your body.",
    "wbc": "White Blood Cells (WBC) are part of your immune system that help defend against infections and inflammation.",
    "platelet": "Platelets are tiny blood cell fragments that help your blood clot to stop bleeding.",
    "cbc": "A Complete Blood Count (CBC) measures red blood cells, white blood cells, hemoglobin, hematocrit, and platelets.",
    "hba1c": "HbA1c reflects your average blood glucose (sugar) levels over roughly the past 2 to 3 months.",
    "tsh": "TSH (Thyroid Stimulating Hormone) is measured to help evaluate how your thyroid gland is functioning.",
    "lipid": "A Lipid Profile typically checks Total Cholesterol, HDL, LDL, and Triglycerides to assess cardiovascular risk factors.",
    "creatinine": "Serum Creatinine is a waste product filtered by the kidneys and is commonly checked to help evaluate kidney function.",
    "gerd": "GERD (Gastroesophageal Reflux Disease) happens when stomach acid frequently flows back into the esophagus, causing heartburn.",
}


def _build_rule_based_response(
    user_message: str,
    context_summary: Optional[str] = None,
) -> str:
    """Transparent rule-based healthcare assistant response when no external LLM key is configured."""
    lowered = user_message.lower().strip()

    # Check if user asks about prescribing or medication
    if any(word in lowered for word in ["prescribe", "prescription", "dosage", "which medicine", "what tablet", "antibiotic"]):
        return (
            "I cannot prescribe medications, recommend starting or stopping any drug, or suggest dosages. "
            "Medication decisions require an in-person or licensed telehealth evaluation by a qualified doctor. "
            "If you share your symptoms or lab report questions, I can explain general health information and precautions."
        )

    # Check medical terminology questions
    for term, explanation in MEDICAL_TERM_GLOSSARY.items():
        if term in lowered:
            extra = f"\n\nYour recent context: {context_summary}" if context_summary else ""
            return (
                f"{explanation}\n\n"
                "Note: Lab values should always be interpreted alongside your printed laboratory reference range "
                "and clinical history by a qualified healthcare professional." + extra
            )

    if any(word in lowered for word in ["fever", "temperature", "chills"]):
        return (
            "A fever is a common sign that your body is responding to an infection or inflammation. "
            "General supportive precautions include resting, drinking plenty of fluids, and monitoring your temperature. "
            "Seek prompt medical care if fever exceeds 102°F (38.9°C), lasts more than 3 days, or occurs with confusion, stiff neck, or breathing difficulty."
        )

    if any(word in lowered for word in ["headache", "migraine"]):
        return (
            "Headaches can be linked to dehydration, screen strain, muscle tension, lack of sleep, or migraine. "
            "General precautions include resting in a quiet room, drinking water, and taking regular breaks from screens. "
            "Seek urgent medical care for a sudden severe headache or headache accompanied by fever, weakness, or vision changes."
        )

    if any(word in lowered for word in ["cough", "cold", "sore throat", "flu"]):
        return (
            "Cough and sore throat commonly accompany upper respiratory viral irritation or seasonal allergies. "
            "General precautions include staying hydrated with warm fluids, resting, and practicing hand hygiene. "
            "Consult a doctor if symptoms worsen, last longer than 10 days, or cause shortness of breath."
        )

    if any(word in lowered for word in ["my report", "my assessment", "summary", "my result", "history"]):
        if context_summary:
            return (
                f"Based on your consented HealthCare AI records: {context_summary}\n\n"
                "Please remember these findings are preliminary educational insights only—discuss them with a qualified doctor."
            )
        return (
            "You haven't completed a symptom analysis or uploaded a medical report yet, or context sharing is turned off. "
            "You can run a Symptom Analysis or upload a lab report from your dashboard, and I can help explain the results."
        )

    if any(word in lowered for word in ["hello", "hi", "hey", "help"]):
        return (
            "Hello! I am the HealthCare AI Assistant (running in built-in rule-based mode). "
            "I can help explain medical terminology (such as Hemoglobin, WBC, HbA1c, TSH), discuss general wellness precautions, "
            "and summarize your consented symptom or report records. I do not diagnose conditions or prescribe medications."
        )

    base = (
        "Thank you for your question. In built-in rule-based mode, I can explain common lab terms "
        "(Hemoglobin, WBC, Platelets, HbA1c, TSH, Lipid Profile, Creatinine), share general self-care precautions, "
        "or review your consented HealthCare AI summary. "
        "For personalized medical advice or diagnosis, please consult a qualified healthcare professional."
    )
    if context_summary:
        base += f"\n\nConsented context available: {context_summary}"
    return base


async def generate_chat_reply(
    user_message: str,
    context_summary: Optional[str] = None,
) -> Tuple[str, bool, str]:
    """
    Generate a safe assistant reply.
    Returns: (reply_text, is_emergency, mode_used)
    """
    triage = evaluate_emergency_triage([], free_text=user_message)
    if triage["is_emergency"]:
        reasons_text = " ".join(triage["reasons"])
        reply = (
            f"🚨 {triage['warning_message']}\n\n"
            f"Detected concern: {reasons_text}\n"
            "Emergency Numbers: 112 / 108 (India) • 911 (US)."
        )
        return reply, True, "safety_triage"

    if OPENAI_API_KEY:
        system_prompt = (
            "You are HealthCare AI Assistant, an educational healthcare information helper. "
            "Rules: Never claim to be a doctor, never give a confirmed diagnosis, never prescribe "
            "or suggest starting/stopping medications, never invent lab values. Encourage professional "
            "medical evaluation when appropriate. Keep explanations clear and concise."
        )
        user_payload = user_message
        if context_summary:
            user_payload = f"User question: {user_message}\n\nConsented user context: {context_summary}"

        try:
            async with httpx.AsyncClient(timeout=15.0) as client:
                resp = await client.post(
                    "https://api.openai.com/v1/chat/completions",
                    headers={"Authorization": f"Bearer {OPENAI_API_KEY}"},
                    json={
                        "model": OPENAI_MODEL,
                        "messages": [
                            {"role": "system", "content": system_prompt},
                            {"role": "user", "content": user_payload},
                        ],
                        "temperature": 0.3,
                        "max_tokens": 350,
                    },
                )
                if resp.status_code == 200:
                    data = resp.json()
                    content = data["choices"][0]["message"]["content"].strip()
                    return f"{content}\n\n_{MEDICAL_DISCLAIMER}_", False, "llm_api"
        except Exception:
            pass

    fallback_reply = _build_rule_based_response(user_message, context_summary=context_summary)
    return fallback_reply, False, "rule_fallback"
