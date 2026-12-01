# API Documentation — HealthCare AI

Interactive Swagger UI is available at `http://127.0.0.1:8000/docs` when the backend is running.

## Endpoints Summary

| Group | Method & Path | Auth | Description |
|---|---|---|---|
| Health | `GET /api/health` | Public | Service health & disclaimer |
| Auth | `POST /api/auth/register` | Public | Register user with explicit consent |
| Auth | `POST /api/auth/login` | Public | Authenticate and receive JWT |
| Auth | `GET /api/auth/me` | Bearer | Current user profile |
| Patient | `GET /api/patient/profile` | Bearer | Get patient profile |
| Patient | `PUT /api/patient/profile` | Bearer | Update patient profile |
| Patient | `DELETE /api/patient/account` | Bearer | Delete account & all records |
| Symptoms | `GET /api/symptoms/catalog` | Public | Categorized symptom catalog |
| Symptoms | `POST /api/symptoms/analyze` | Bearer | Safety triage + ML association |
| Symptoms | `GET /api/symptoms/history` | Bearer | User symptom history |
| Reports | `POST /api/reports/upload` | Bearer | Upload PDF/JPG/PNG & extract labs |
| Reports | `GET /api/reports` | Bearer | List user's uploaded reports |
| Reports | `PUT /api/reports/{id}/review` | Bearer | Review/correct extracted values |
| Reports | `DELETE /api/reports/{id}` | Bearer | Delete report & file |
| Combined | `POST /api/assessment/combined` | Bearer | Combine symptoms & report |
| Chat | `POST /api/chat/message` | Bearer | AI assistant reply + safety triage |
| Dashboard | `GET /api/dashboard/summary` | Bearer | Real-time user summary stats |
| ML | `GET /api/ml/performance` | Bearer | Experimental model metrics |
