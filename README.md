# HealthCare AI — AI-Powered Healthcare Diagnosis Assistant Agent

> **Medical Safety Disclaimer:** HealthCare AI is an educational healthcare assistance tool. It does not provide a confirmed medical diagnosis, replace a qualified healthcare professional, or prescribe treatment. Seek professional medical advice for health concerns. In an emergency, contact emergency services immediately (**112** in India).

## 1. Project Overview
HealthCare AI is a BTech Artificial Intelligence and Machine Learning (AIML) academic mini-project featuring:
- **FastAPI Backend (`backend/`)**: JWT authentication, SQLAlchemy ORM (SQLite/PostgreSQL-ready), safety-first emergency triage, PyMuPDF + Tesseract OCR report parsing, combined health assessment, and AI chatbot (optional LLM API + transparent rule-based fallback).
- **Web Frontend (`web/` + `backend/portal.html`)**: Futuristic Dark-Navy & Cyan glassmorphism UI. Full React + Vite + Tailwind source is in `web/`, and a zero-build fallback portal is served directly by FastAPI at `http://127.0.0.1:8000/`.
- **Android Mobile App (`mobile/`)**: Flutter Material 3 application using `dio` and `flutter_secure_storage` connected to the shared FastAPI backend.
- **Experimental ML Pipeline (`ml/`)**: Symptom preprocessing, clearly labeled synthetic demonstration dataset, evaluation metrics (accuracy, macro precision, recall, F1-score, confusion matrix).

## 2. Environment & Dependency Notes
- **Python Backend**: Tested and running on Python 3.12 with FastAPI, Uvicorn, SQLAlchemy, PyJWT, Passlib/bcrypt, PyMuPDF, Pillow, NumPy, Pandas, and Pytest.
- **Scikit-learn / SciPy Fallback**: On Windows systems where Application Control blocks `scipy` compiled `.pyd` binaries, `backend/app/ai/ml_engine.py` automatically falls back to a pure-NumPy Bernoulli Naive Bayes classifier trained on the same synthetic dataset.
- **Node.js / Flutter / Tesseract OCR**: `web/` (React+Vite) and `mobile/` (Flutter) source projects are complete and ready to build once Node.js and Flutter SDK are installed. If the `tesseract` binary is not installed on the host, image OCR gracefully notifies the user and allows manual lab value review.

## 3. Quick Start (Backend + Built-In Web Portal)

```powershell
# 1. Install Python dependencies
python -m pip install -r backend/requirements.txt

# 2. (Optional) Train & evaluate the experimental ML model
python ml/training/train_model.py

# 3. Start the FastAPI server (serves API, Swagger UI, and Web Portal)
python -m uvicorn backend.main:app --host 127.0.0.1 --port 8000 --reload
```

- **Web Portal:** `http://127.0.0.1:8000/`
- **Swagger API Docs:** `http://127.0.0.1:8000/docs`

## 4. Running the React Web Frontend (Requires Node.js 18+)

```powershell
cd web
npm install
npm run dev
```

## 5. Building the Android APK (Requires Flutter SDK)

```powershell
cd mobile
flutter pub get
flutter run          # Run on emulator/device
flutter build apk    # Build release APK
```

## 6. Running Automated Tests

```powershell
python -m pytest backend/tests/test_api.py -v
```

## 7. Documentation
- [System Architecture & Diagrams](docs/architecture.md)
- [Database Design & ER Diagram](docs/database_design.md)
- [API Documentation](docs/api_documentation.md)
- [User Manual](docs/user_manual.md)
