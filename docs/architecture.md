# System Architecture — HealthCare AI

## 1. High-Level Architecture

```mermaid
flowchart TB
    Web["React + Vite + Tailwind Web App (or Built-in Portal)"]
    Mobile["Flutter Android Material 3 App"]
    API["FastAPI REST Backend (JWT + Rate Limiting)"]
    Triage["Safety-First Emergency Triage Layer (112)"]
    ML["Experimental ML Engine (Scikit-learn / NumPy BernoulliNB)"]
    Parser["Report Pipeline (PyMuPDF + Pillow + Tesseract OCR)"]
    Chat["AI Health Assistant (Optional LLM API / Rule-Based Fallback)"]
    DB[("SQLite / SQLAlchemy ORM")]
    Storage[("Randomized Server Uploads")]

    Web -->|HTTPS / REST + JWT| API
    Mobile -->|Dio + Secure Storage| API
    API --> Triage
    Triage -->|Non-Emergency| ML
    API --> Parser
    API --> Chat
    API --> DB
    Parser --> Storage
```

## 2. Data Flow Diagram (Symptom & Report Processing)

```mermaid
flowchart LR
    U["Patient"] --> S["Submit Symptoms / Upload Report"]
    S --> V["Input & File Validation"]
    V --> T{"Red-Flag Emergency?"}
    T -- Yes --> E["Stop Routine ML & Show 112 Emergency Warning"]
    T -- No --> P["Preprocess Symptoms / Extract PDF & OCR Lab Values"]
    P --> R["Compare Against Printed Lab Ranges & Run ML Associations"]
    R --> DB[("Save With User Consent")]
    DB --> D["Display Preliminary Summary & Precautions"]
```

## 3. Use Case Diagram

```mermaid
flowchart LR
    Patient(("Patient")) --> UC1["Register & Give Consent"]
    Patient --> UC2["Login (JWT)"]
    Patient --> UC3["Analyze Symptoms + Emergency Triage"]
    Patient --> UC4["Upload & Review Medical Report"]
    Patient --> UC5["Run Combined Health Assessment"]
    Patient --> UC6["Chat with AI Health Assistant"]
    Patient --> UC7["Manage History & Delete Account"]
```
