# AI-Based Smart Job Portal: MCA Final Year Project Report

## 1. Project Introduction
An online recruitment platform connecting job seekers, recruiters and administrators. It offers profile and resume management, job search, explainable AI job recommendations, application tracking, interview scheduling, notifications and analytics.

## 2. Problem Statement
Job seekers struggle to judge which openings fit their skills, and recruiters spend time screening unsuitable applications. Existing portals give keyword search but little explanation of fit.

## 3. Objectives
Build a role-based, secure portal; parse resumes and let users verify results; recommend jobs with transparent 0-100 scores; manage the full application and interview lifecycle; provide analytics from live data.

## 4. Existing System
Manual or keyword-only portals: no match explanation, no skill-gap feedback, limited recruiter analytics, scattered communication.

## 5. Proposed System
Single platform with TF-IDF/cosine + skill/experience/education scoring, resume analysis, status history, email and in-app notifications, and recruiter/admin dashboards, all on MongoDB.

## 6. Scope
Candidates, recruiters, admins; PDF/DOCX resumes; English-language content; INR salary ranges. Out of scope: payments, video calling, trained ML models, mobile apps.

## 7. Hardware Requirements
Development: 4 GB RAM (8 GB recommended), dual-core CPU, 2 GB free disk. Server: 1 vCPU, 1 GB RAM minimum.

## 8. Software Requirements
Python 3.10+, Django, MongoEngine/PyMongo, MongoDB 6+ or Atlas, scikit-learn, pandas, NumPy, PyMuPDF, python-docx, Pillow, Bootstrap 5, Chart.js, Git. Any modern browser.

## 9. System Architecture
```mermaid
flowchart LR
  B[Browser: HTML/CSS/Bootstrap/JS/Chart.js] -->|HTTP| D[Django views + forms]
  D --> A[Auth middleware + RBAC]
  D --> R[Recommendation engine: scikit-learn]
  D --> P[Resume parser: PyMuPDF / python-docx]
  D --> M[(MongoDB via MongoEngine)]
  D --> E[Email SMTP]
  D --> F[Media files: logos, photos, protected resumes]
```
Layers: presentation (templates), application (views, forms, services), data (MongoEngine documents), AI (engine).

## 10. Use Case Descriptions
* **Candidate:** register/verify, edit profile, upload and verify resume, search/filter jobs, view match explanation, save jobs, apply, track/withdraw, view interviews and notifications.
* **Recruiter:** register (needs admin approval), manage company, post/edit/delete jobs, review ranked applications, change status, add notes, download authorised resumes, schedule interviews, view analytics, search candidates.
* **Admin:** log in securely, approve/suspend recruiters, suspend users, moderate jobs, view all applications, dashboards, charts, CSV export.

## 11. Database Design (MongoDB collections)
users, candidate_profiles, recruiter_profiles, companies, jobs, resumes, applications, application_history, interviews, notifications, saved_jobs. Key fields and indexes are defined in each app's `models.py`.

| Collection | Indexes |
|---|---|
| users | unique email, role, created_at |
| jobs | title, location, required_skills, company, recruiter, (status, deadline) |
| applications | candidate, job, status, **unique (candidate, job)** |
| notifications | user, (user, is_read), created_at |
| saved_jobs | unique (candidate, job) |
| candidate_profiles | unique user, skills, location |

## 12. ER-style Relationship Diagram (MongoDB references)
```mermaid
erDiagram
  USERS ||--o| CANDIDATE_PROFILES : has
  USERS ||--o| RECRUITER_PROFILES : has
  COMPANIES ||--o{ RECRUITER_PROFILES : employs
  COMPANIES ||--o{ JOBS : offers
  USERS ||--o{ JOBS : posts
  CANDIDATE_PROFILES ||--o{ RESUMES : uploads
  CANDIDATE_PROFILES ||--o{ APPLICATIONS : submits
  JOBS ||--o{ APPLICATIONS : receives
  RESUMES ||--o{ APPLICATIONS : attached
  APPLICATIONS ||--o{ APPLICATION_HISTORY : logs
  APPLICATIONS ||--o{ INTERVIEWS : schedules
  CANDIDATE_PROFILES ||--o{ SAVED_JOBS : bookmarks
  JOBS ||--o{ SAVED_JOBS : bookmarked
  USERS ||--o{ NOTIFICATIONS : receives
```
References are ObjectIds (ReferenceField); child documents cascade on delete.

## 13. Data Flow Diagrams
**Level 0:** Candidate / Recruiter / Admin <-> Smart Job Portal <-> MongoDB, SMTP.
**Level 1 (apply flow):**
```mermaid
flowchart TD
  C[Candidate] --> V{Job open and not applied?}
  V -- no --> X[Show error]
  V -- yes --> S[Compute match score]
  S --> W[(applications)]
  W --> H[(application_history)]
  W --> N[(notifications: candidate and recruiter)]
```
**Level 1 (resume flow):** Upload -> validate (type, size, magic bytes) -> store with random name -> extract text -> rule-based parse -> candidate verifies/edits -> save `verified` data -> used in matching.

## 14. Module Descriptions
Authentication, Candidate, Recruiter/Company, Jobs, Search, Resume, Recommendation, Applications, Interviews, Notifications, Analytics, Admin (see README structure).

## 15. Implementation Details
* **Auth:** custom `users` collection; `make_password`/`check_password`; signed tokens (django.core.signing) for verification (3 days) and reset (1 hour, invalid once password changes); session cookie holds only the user id; middleware reloads the user on every request.
* **RBAC:** `role_required()` decorator (anonymous -> login, wrong role -> 403) plus object-level ownership queries (e.g. `Job.objects(id=pk, recruiter=user)`).
* **Recommendation:** `score = 100*(0.30*text + 0.40*skills + 0.15*experience + 0.15*education)`; skill aliases (js -> javascript); explanation, matching/missing skills, learning areas returned.
* **Resume parser:** PyMuPDF / python-docx extract text; heading-based sectioning; regex for email/phone; skills only from a vocabulary + skills section; candidate verifies before use.
* **Analytics:** MongoDB `$group`/`$unwind`; monthly trends via pandas; JSON APIs feed Chart.js.

## 16. Testing Documentation
57 automated tests (`python manage.py test core`) in `core/tests/`. Result of the last run in the development environment: **57 passed, 0 failed** (with an in-memory MongoDB mock). Manual test checklist to execute on real MongoDB before submission: register both roles with real SMTP, upload real PDFs/DOCX, apply and schedule interviews, check charts in the browser.

| Area | Example cases |
|---|---|
| Auth | weak password, duplicate email, unverified login, open redirect, rate limit, CSRF |
| RBAC | every protected URL as anonymous/wrong role |
| Jobs | invalid salary/deadline, other recruiter's job, filters, pagination, expired jobs hidden |
| Resume | .exe, fake PDF, oversize, corrupt PDF, no invented data, download authorisation |
| Applications | duplicate (view + DB index), expired job, status history, withdraw rules |
| Interviews | past date, missing link, email sent, unauthorised recruiter |

## 17. Screenshots Checklist
Landing, login, registration (both roles), candidate dashboard, profile with completion bar, resume review page, resume analysis, job list with filters, job detail with match panel, recommended jobs, apply form, my applications with history, recruiter dashboard, job form, application review, interview form, notifications, recruiter analytics, admin dashboard, users/approval, reports.

## 18. Limitations
Rule-based parsing; scores are heuristic (not a trained model); signed-cookie sessions; in-process rate limiting; local media storage; English only; no real-time chat or video.

## 19. Future Enhancements
Sentence-embedding similarity, resume ranking with learned weights, Redis rate limiting/caching, object-storage uploads, calendar (ICS) invites, REST API with token auth, multilingual support, two-factor authentication.

## 20. Conclusion
The system delivers an end-to-end, MongoDB-backed recruitment workflow with transparent AI matching, suitable for demonstration and extension.
