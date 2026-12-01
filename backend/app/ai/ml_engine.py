"""
backend/app/ai/ml_engine.py
---------------------------
Experimental AI/ML Symptom Association Engine for BTech AIML demonstration.

Transparency & Provenance:
- Dataset: Clearly labeled synthetic educational dataset (`ml/datasets/synthetic_symptom_dataset.csv`).
- Primary target algorithm: Scikit-learn RandomForestClassifier.
- Environment-safe fallback: If Windows OS Application Control blocks `scipy` compiled DLLs,
  a pure-NumPy Multinomial Naive Bayes classifier trains and evaluates on the exact same
  synthetic dataset using train/test split, precision, recall, F1-score, and confusion matrix.
- Output framing: Preliminary symptom associations only (never a confirmed medical diagnosis).
"""

import json
import random
from pathlib import Path
from typing import Any, Dict, List, Optional

import numpy as np
import pandas as pd

from backend.app.ai.symptom_processor import SYMPTOM_IDS

PROJECT_ROOT = Path(__file__).resolve().parents[3]
DATASET_PATH = PROJECT_ROOT / "ml" / "datasets" / "synthetic_symptom_dataset.csv"
EVAL_METRICS_PATH = PROJECT_ROOT / "ml" / "evaluation" / "metrics.json"
NUMPY_MODEL_PATH = PROJECT_ROOT / "ml" / "models" / "symptom_model_numpy.json"
SKLEARN_MODEL_PATH = PROJECT_ROOT / "ml" / "models" / "symptom_model_sklearn.joblib"

MODEL_VERSION = "1.0.0-edu-synthetic"

CONDITION_KNOWLEDGE: Dict[str, Dict[str, Any]] = {
    "Upper Respiratory Viral Pattern (e.g., Common Cold)": {
        "primary": ["runny_nose", "sneezing", "sore_throat", "cough"],
        "secondary": ["fatigue", "headache", "fever"],
        "description": "Pattern commonly associated with mild upper respiratory viral irritation.",
        "precautions": [
            "Rest adequately and drink warm fluids such as water or clear broth.",
            "Wash hands frequently and cover coughs or sneezes.",
            "Consult a doctor if symptoms worsen or persist beyond 7–10 days.",
        ],
    },
    "Febrile Viral Pattern (e.g., Influenza-like Illness)": {
        "primary": ["fever", "high_fever", "body_pain", "chills", "fatigue", "cough"],
        "secondary": ["headache", "sore_throat", "runny_nose"],
        "description": "Pattern involving systemic fever, body aches, and fatigue.",
        "precautions": [
            "Monitor body temperature and maintain steady hydration.",
            "Rest and avoid strenuous activity while febrile.",
            "Seek medical evaluation if high fever persists beyond 48–72 hours.",
        ],
    },
    "Allergic Rhinitis / Environmental Sensitivity": {
        "primary": ["sneezing", "itchy_eyes", "runny_nose", "red_eyes"],
        "secondary": ["cough", "fatigue", "headache"],
        "description": "Pattern frequently linked to airborne triggers such as pollen or dust.",
        "precautions": [
            "Minimize exposure to dust, smoke, and known environmental triggers.",
            "Rinse face and eyes with clean water after outdoor exposure.",
            "Discuss persistent allergy symptoms with a licensed clinician.",
        ],
    },
    "Acute Gastrointestinal Upset": {
        "primary": ["nausea", "vomiting", "diarrhea", "abdominal_pain"],
        "secondary": ["fever", "fatigue", "excessive_thirst", "dizziness"],
        "description": "Digestive pattern involving stomach cramps, nausea, or fluid loss.",
        "precautions": [
            "Sip oral rehydration solution (ORS) or clean water frequently.",
            "Choose bland, gentle foods once nausea settles; avoid oily or spicy meals.",
            "Seek prompt care if unable to keep fluids down or if dizziness worsens.",
        ],
    },
    "Migraine-Associated Headache Pattern": {
        "primary": ["throbbing_headache", "light_sensitivity", "nausea", "headache"],
        "secondary": ["dizziness", "fatigue", "neck_stiffness"],
        "description": "Neurological headache pattern often accompanied by light sensitivity.",
        "precautions": [
            "Rest in a quiet, dimly lit room and stay hydrated.",
            "Track potential triggers such as missed meals, stress, or sleep changes.",
            "Consult a physician for recurrent or severe headaches.",
        ],
    },
    "Tension Headache Pattern": {
        "primary": ["headache", "neck_stiffness", "fatigue"],
        "secondary": ["dizziness", "light_sensitivity"],
        "description": "Common headache pattern linked to neck tension, screen strain, or dehydration.",
        "precautions": [
            "Take regular screen breaks and practice gentle neck/shoulder stretching.",
            "Drink water consistently throughout the day and prioritize sleep.",
            "Consult a healthcare professional if headaches become frequent.",
        ],
    },
    "Lower Airway Irritation (e.g., Bronchial Pattern)": {
        "primary": ["cough", "chest_tightness", "wheezing", "fatigue"],
        "secondary": ["sore_throat", "fever", "body_pain"],
        "description": "Respiratory pattern involving persistent cough or airway tightness.",
        "precautions": [
            "Avoid smoke, dust, and cold dry air.",
            "Stay hydrated and rest; monitor breathing comfort closely.",
            "Seek urgent medical care immediately if breathing difficulty develops.",
        ],
    },
    "Acid Reflux / Dyspepsia Pattern": {
        "primary": ["heartburn", "bloating", "nausea"],
        "secondary": ["sore_throat", "cough"],
        "description": "Upper digestive discomfort often occurring after meals or when lying down.",
        "precautions": [
            "Eat smaller meals and avoid lying flat for 2–3 hours after eating.",
            "Limit spicy, fried, or acidic foods.",
            "Always seek urgent evaluation if chest burning feels severe or spreads to arm/jaw.",
        ],
    },
    "Urinary Tract Irritation Pattern": {
        "primary": ["burning_urination", "frequent_urination", "abdominal_pain"],
        "secondary": ["fever", "chills", "fatigue"],
        "description": "Urinary discomfort pattern that warrants clinical urinalysis.",
        "precautions": [
            "Drink ample clean water and do not delay urination.",
            "Schedule a clinic visit for proper laboratory urine testing.",
            "Seek prompt care if fever, chills, or lower back pain appears.",
        ],
    },
    "Dehydration / Heat Stress Pattern": {
        "primary": ["excessive_thirst", "dizziness", "fatigue", "headache"],
        "secondary": ["nausea", "body_pain"],
        "description": "Fluid and electrolyte depletion pattern.",
        "precautions": [
            "Move to a cool, shaded area and sip water or electrolyte solution slowly.",
            "Rest and avoid heavy exertion in hot environments.",
            "Seek emergency help if confusion or fainting occurs.",
        ],
    },
    "Dermatological Sensitivity / Rash Pattern": {
        "primary": ["skin_rash", "skin_itching"],
        "secondary": ["red_eyes", "sneezing", "fatigue"],
        "description": "Skin irritation pattern potentially linked to contact sensitivity.",
        "precautions": [
            "Avoid scratching and wash gently with lukewarm water and mild soap.",
            "Avoid suspected triggers such as new cosmetics or detergents.",
            "Seek immediate emergency care if rash occurs with facial swelling or breathing trouble.",
        ],
    },
}


def generate_synthetic_dataset(samples_per_class: int = 100, seed: int = 42) -> pd.DataFrame:
    """Create a clearly labeled synthetic dataset for educational ML demonstration."""
    rng = random.Random(seed)
    rows: List[Dict[str, Any]] = []
    non_emergency_features = [
        s for s in SYMPTOM_IDS
        if s not in {"severe_chest_pain", "breathing_difficulty", "loss_of_consciousness", "stroke_signs", "severe_bleeding"}
    ]

    for label, profile in CONDITION_KNOWLEDGE.items():
        primary = list(profile["primary"])
        secondary = list(profile["secondary"])
        for _ in range(samples_per_class):
            row = {s: 0 for s in SYMPTOM_IDS}
            count = 0
            for s in primary:
                if s in row and rng.random() < 0.82:
                    row[s] = 1
                    count += 1
            while count < min(2, len(primary)):
                chosen = rng.choice(primary)
                if chosen in row and row[chosen] == 0:
                    row[chosen] = 1
                    count += 1
            for s in secondary:
                if s in row and rng.random() < 0.32:
                    row[s] = 1
            if rng.random() < 0.12:
                row[rng.choice(non_emergency_features)] = 1
            row["target_pattern"] = label
            rows.append(row)

    df = pd.DataFrame(rows).sample(frac=1.0, random_state=seed).reset_index(drop=True)
    DATASET_PATH.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(DATASET_PATH, index=False)
    return df


def _compute_classification_metrics(
    y_true: List[str],
    y_pred: List[str],
    classes: List[str],
) -> Dict[str, Any]:
    """Compute accuracy, macro precision, recall, F1-score, and confusion matrix using NumPy."""
    idx_map = {cls: i for i, cls in enumerate(classes)}
    n = len(classes)
    cm = np.zeros((n, n), dtype=int)
    for yt, yp in zip(y_true, y_pred):
        cm[idx_map[yt], idx_map[yp]] += 1

    precisions, recalls, f1s = [], [], []
    for i in range(n):
        tp = cm[i, i]
        fp = cm[:, i].sum() - tp
        fn = cm[i, :].sum() - tp
        p = tp / (tp + fp) if (tp + fp) > 0 else 0.0
        r = tp / (tp + fn) if (tp + fn) > 0 else 0.0
        f1 = (2 * p * r / (p + r)) if (p + r) > 0 else 0.0
        precisions.append(p)
        recalls.append(r)
        f1s.append(f1)

    accuracy = float(np.trace(cm) / cm.sum()) if cm.sum() > 0 else 0.0
    return {
        "accuracy": round(accuracy * 100, 2),
        "precision_macro": round(float(np.mean(precisions)) * 100, 2),
        "recall_macro": round(float(np.mean(recalls)) * 100, 2),
        "f1_macro": round(float(np.mean(f1s)) * 100, 2),
        "confusion_matrix": cm.tolist(),
        "classes": classes,
    }


class NumpyBernoulliNB:
    """Pure-NumPy Bernoulli Naive Bayes classifier for binary symptom vectors."""

    def __init__(self, alpha: float = 1.0):
        self.alpha = alpha
        self.classes_: List[str] = []
        self.class_log_prior_: np.ndarray = np.array([])
        self.feature_prob_: np.ndarray = np.array([])

    def fit(self, X: np.ndarray, y: List[str]) -> "NumpyBernoulliNB":
        self.classes_ = sorted(list(set(y)))
        n_classes = len(self.classes_)
        n_features = X.shape[1]
        y_arr = np.array(y)

        priors = np.zeros(n_classes, dtype=float)
        probs = np.zeros((n_classes, n_features), dtype=float)

        for idx, cls in enumerate(self.classes_):
            X_c = X[y_arr == cls]
            priors[idx] = np.log(len(X_c) / len(y))
            probs[idx] = (X_c.sum(axis=0) + self.alpha) / (len(X_c) + 2.0 * self.alpha)

        self.class_log_prior_ = priors
        self.feature_prob_ = np.clip(probs, 1e-6, 1.0 - 1e-6)
        return self

    def predict_proba(self, X: np.ndarray) -> np.ndarray:
        log_p = np.log(self.feature_prob_)
        log_1_p = np.log(1.0 - self.feature_prob_)
        log_likelihood = X @ log_p.T + (1.0 - X) @ log_1_p.T + self.class_log_prior_
        log_likelihood -= log_likelihood.max(axis=1, keepdims=True)
        exp_scores = np.exp(log_likelihood)
        return exp_scores / exp_scores.sum(axis=1, keepdims=True)

    def predict(self, X: np.ndarray) -> List[str]:
        probs = self.predict_proba(X)
        return [self.classes_[int(i)] for i in np.argmax(probs, axis=1)]

    def to_dict(self) -> Dict[str, Any]:
        return {
            "alpha": self.alpha,
            "classes": self.classes_,
            "class_log_prior": self.class_log_prior_.tolist(),
            "feature_prob": self.feature_prob_.tolist(),
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "NumpyBernoulliNB":
        obj = cls(alpha=float(data["alpha"]))
        obj.classes_ = list(data["classes"])
        obj.class_log_prior_ = np.array(data["class_log_prior"], dtype=float)
        obj.feature_prob_ = np.array(data["feature_prob"], dtype=float)
        return obj


def train_experimental_model() -> Dict[str, Any]:
    """
    Train and evaluate the experimental symptom classification model.
    Uses Scikit-learn RandomForestClassifier when available; falls back to NumPy BernoulliNB
    if OS policy restricts scipy DLLs.
    """
    df = generate_synthetic_dataset(samples_per_class=100, seed=42)
    X = df[SYMPTOM_IDS].to_numpy(dtype=float)
    y = df["target_pattern"].tolist()

    # Deterministic 80/20 train/test split
    rng = np.random.default_rng(42)
    indices = np.arange(len(df))
    rng.shuffle(indices)
    split_idx = int(0.8 * len(df))
    train_idx, test_idx = indices[:split_idx], indices[split_idx:]

    X_train, X_test = X[train_idx], X[test_idx]
    y_train = [y[i] for i in train_idx]
    y_test = [y[i] for i in test_idx]

    classes = sorted(list(CONDITION_KNOWLEDGE.keys()))
    engine_used = "NumPy BernoulliNB (Fallback)"

    # Try Scikit-learn first
    try:
        import joblib
        from sklearn.ensemble import RandomForestClassifier

        rf = RandomForestClassifier(n_estimators=150, max_depth=14, random_state=42)
        rf.fit(X_train, y_train)
        y_pred = list(rf.predict(X_test))

        # Fit full dataset for runtime
        rf_full = RandomForestClassifier(n_estimators=150, max_depth=14, random_state=42)
        rf_full.fit(X, y)
        SKLEARN_MODEL_PATH.parent.mkdir(parents=True, exist_ok=True)
        joblib.dump(rf_full, SKLEARN_MODEL_PATH)
        engine_used = "Scikit-learn RandomForestClassifier"
    except Exception:
        # Always train & persist the NumPy fallback model so runtime works reliably
        pass

    nb = NumpyBernoulliNB(alpha=1.0).fit(X_train, y_train)
    nb_pred = nb.predict(X_test)
    metrics = _compute_classification_metrics(y_test, nb_pred, classes)

    if engine_used == "Scikit-learn RandomForestClassifier":
        metrics = _compute_classification_metrics(y_test, y_pred, classes)

    nb_full = NumpyBernoulliNB(alpha=1.0).fit(X, y)
    NUMPY_MODEL_PATH.parent.mkdir(parents=True, exist_ok=True)
    NUMPY_MODEL_PATH.write_text(json.dumps(nb_full.to_dict(), indent=2), encoding="utf-8")

    evaluation_payload = {
        "model_version": MODEL_VERSION,
        "algorithm": engine_used,
        "dataset_provenance": "Synthetic Educational Demonstration Dataset (Not Real Clinical Data)",
        "dataset_rows": int(len(df)),
        "train_rows": int(len(train_idx)),
        "test_rows": int(len(test_idx)),
        "num_features": len(SYMPTOM_IDS),
        "num_classes": len(classes),
        "disclaimer": (
            "Experimental metrics reflect performance on synthetic educational data only "
            "and do NOT represent real-world clinical accuracy."
        ),
        **metrics,
    }

    EVAL_METRICS_PATH.parent.mkdir(parents=True, exist_ok=True)
    EVAL_METRICS_PATH.write_text(json.dumps(evaluation_payload, indent=2), encoding="utf-8")
    return evaluation_payload


_LOADED_MODEL: Optional[Any] = None
_LOADED_METRICS: Optional[Dict[str, Any]] = None


def get_model_and_metrics():
    """Load cached model & evaluation metrics, training automatically on first use."""
    global _LOADED_MODEL, _LOADED_METRICS
    if _LOADED_METRICS is None or not EVAL_METRICS_PATH.exists() or not NUMPY_MODEL_PATH.exists():
        _LOADED_METRICS = train_experimental_model()

    if _LOADED_MODEL is None:
        if SKLEARN_MODEL_PATH.exists():
            try:
                import joblib
                _LOADED_MODEL = joblib.load(SKLEARN_MODEL_PATH)
            except Exception:
                _LOADED_MODEL = NumpyBernoulliNB.from_dict(
                    json.loads(NUMPY_MODEL_PATH.read_text(encoding="utf-8"))
                )
        else:
            _LOADED_MODEL = NumpyBernoulliNB.from_dict(
                json.loads(NUMPY_MODEL_PATH.read_text(encoding="utf-8"))
            )
    return _LOADED_MODEL, _LOADED_METRICS


def analyze_symptom_associations(normalized_symptoms: List[str]) -> Dict[str, Any]:
    """
    Run the experimental ML classifier to produce top 3 possible symptom associations
    alongside educational context and general precautions.
    """
    if not normalized_symptoms:
        raise ValueError("At least one valid symptom is required for analysis.")

    model, metrics = get_model_and_metrics()
    vector = np.array([[1.0 if s in normalized_symptoms else 0.0 for s in SYMPTOM_IDS]])
    probs = model.predict_proba(vector)[0]
    classes = list(model.classes_)

    ranked = sorted(zip(classes, probs), key=lambda x: x[1], reverse=True)[:3]

    associations: List[Dict[str, Any]] = []
    precautions: List[str] = []
    seen_precautions = set()

    for name, score in ranked:
        info = CONDITION_KNOWLEDGE.get(name, {})
        associations.append(
            {
                "pattern_name": name,
                "relative_match_score": round(float(score) * 100, 1),
                "description": info.get("description", ""),
                "note": "Educational pattern match only — not a confirmed medical diagnosis.",
            }
        )
        for tip in info.get("precautions", []):
            if tip not in seen_precautions:
                seen_precautions.add(tip)
                precautions.append(tip)

    return {
        "associations": associations,
        "general_precautions": precautions[:5],
        "model_version": metrics.get("model_version", MODEL_VERSION),
        "algorithm": metrics.get("algorithm", "Experimental ML Classifier"),
    }
