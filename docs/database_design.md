# Database Design — HealthCare AI

HealthCare AI uses **SQLAlchemy ORM** configured for **SQLite** in development (`sqlite:///./healthcare.db`) and ready for **PostgreSQL** via the `DATABASE_URL` environment variable.

## Entity-Relationship Diagram

```mermaid
erDiagram
    USERS ||--o| PATIENT_PROFILES : has
    USERS ||--o{ SYMPTOM_ASSESSMENTS : submits
    USERS ||--o{ MEDICAL_REPORTS : uploads
    MEDICAL_REPORTS ||--o{ EXTRACTED_LAB_VALUES : contains
    USERS ||--o{ HEALTH_ASSESSMENT_RESULTS : generates
    USERS ||--o{ CHAT_MESSAGES : exchanges
    USERS ||--o{ USER_CONSENTS : grants

    USERS {
        int id PK
        string full_name
        string email UK
        string password_hash
        string role
        datetime created_at
    }
    PATIENT_PROFILES {
        int id PK
        int user_id FK
        string phone
        int age
        string gender
        string blood_group
    }
    SYMPTOM_ASSESSMENTS {
        int id PK
        int user_id FK
        string main_symptom
        string severity
        bool is_emergency
        datetime created_at
    }
    MEDICAL_REPORTS {
        int id PK
        int user_id FK
        string original_filename
        string stored_filename UK
        datetime retention_expires_at
    }
    EXTRACTED_LAB_VALUES {
        int id PK
        int report_id FK
        string test_name
        string measured_value
        string reference_range
        string status_indicator
    }
```

## Retention & Privacy Policy
- Passwords are never stored in plaintext (`bcrypt` / `pbkdf2_sha256` via `passlib`).
- Uploaded files use randomized UUID server-side filenames and include a `retention_expires_at` timestamp (`REPORT_RETENTION_DAYS`, default 30 days).
- Users can delete individual reports, symptom records, or their entire account at any time.
