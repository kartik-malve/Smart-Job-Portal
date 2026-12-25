# AI-Based Smart Job Portal (MCA Final Year Project)

Django + **MongoDB (MongoEngine)** recruitment platform with candidate, recruiter and admin roles, resume parsing, and a **local** scikit-learn recommendation engine (TF-IDF + cosine similarity + skill/experience/education matching). No paid AI API is used.

## MongoDB-only design (important for viva)
* `DATABASES = {}`: Django's relational ORM is **not** configured. Every record lives in MongoDB.
* Models use **MongoEngine**; analytics use MongoDB aggregation pipelines (`$group`, `$unwind`) plus pandas.
* `django.contrib.auth` and Django's admin need a relational DB, so they are replaced by: a custom `users` collection (PBKDF2 hashes via Django's hasher), role decorators (`core/decorators.py`), signed-cookie sessions, and a custom admin panel (`/portal-admin/`).

## Quick start
```bash
python -m venv .venv && source .venv/bin/activate      # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env                                   # then edit values (never commit .env)
python manage.py checkdb                               # verifies MongoDB connection + creates indexes
python manage.py seed_demo                             # 16 jobs, 5 companies, 8 candidates, applications, interviews
python manage.py createadmin --email you@example.com   # your own real admin (password prompted)
python manage.py runserver
```
Open http://127.0.0.1:8000. Emails print in the terminal by default (console backend), so verification and reset links appear there.

**MongoDB options** (`.env`): local `MONGODB_URI=mongodb://localhost:27017`, or Atlas `mongodb+srv://USER:PASS@cluster.xxxx.mongodb.net/?retryWrites=true&w=majority` (add your IP in Atlas Network Access).

## Demo accounts (fictional; password `DemoPass#123`)
| Role | Login |
|---|---|
| Admin | admin@demo.example.com at `/accounts/admin-login/` |
| Recruiter (approved) | recruiter1 ... recruiter4 @demo.example.com |
| Recruiter (pending approval) | recruiter5@demo.example.com |
| Candidate | candidate1 ... candidate8 @demo.example.com |

`python manage.py seed_demo --reset` removes and rebuilds only `@demo.example.com` data.

## Tests
```bash
python manage.py test core      # 57 tests, run against an in-memory MongoDB mock (mongomock)
```
Covers registration, verification, login/logout, RBAC, profiles, jobs, search, resume upload/parsing/authorised download, recommendations, applications (incl. duplicate prevention), interviews + email, notifications, admin, analytics, seeding and a page-render smoke test.
> The tests use `mongomock`; run the app against a real MongoDB/Atlas for your demo and confirm `checkdb` succeeds.

## Match score (0-100)
`30% TF-IDF cosine similarity + 40% skills (required=1, preferred=0.5) + 15% experience + 15% education`. Cosine >= 0.40 counts as a full text match. Unknown education is scored neutrally (0.5) and the explanation says so. See `recommendations/engine.py`.

## Structure
`core` (landing, decorators, validators, Mongo connection) | `accounts` | `candidates` | `recruiters` | `companies` | `jobs` | `resumes` (parser, secure download) | `recommendations` (engine, analysis) | `applications` | `interviews` | `notifications` | `analytics` | `adminpanel`.

## Security summary
CSRF on all forms; PBKDF2 password hashing; strong-password rule; email verification; single-use signed reset links (no user enumeration); rate limiting on login/register/reset; role decorators (403 on wrong role); object-level ownership checks; upload validation (extension, size, magic bytes, Pillow image verify, random filenames); resumes are **never** served from `/media/` and downloads are authorised per user; open-redirect protection; secrets only via environment variables; HTTPS/HSTS/secure cookies when `DJANGO_DEBUG=False`.

## Deployment (Render / Railway / any VPS)
1. Create a MongoDB Atlas cluster and database user; put the URI in the host's environment variables.
2. Set env vars: `DJANGO_SECRET_KEY`, `DJANGO_DEBUG=False`, `DJANGO_ALLOWED_HOSTS=yourdomain`, `CSRF_TRUSTED_ORIGINS=https://yourdomain`, `MONGODB_URI`, `MONGODB_DB`, `SITE_URL`, SMTP settings (`EMAIL_BACKEND=django.core.mail.backends.smtp.EmailBackend`).
3. Build: `pip install -r requirements.txt && python manage.py collectstatic --noinput`. Start: `gunicorn config.wsgi`.
4. Run `python manage.py checkdb` and `createadmin` once.
5. **Media storage:** uploaded files go to `media/` on local disk, which is wiped on most free hosts. For production mount a persistent disk or move uploads to object storage (S3/Cloudinary) by replacing `store_upload()` in `core/utils.py`.
Deployment has **not** been performed or tested by the author of this code; follow the steps above and verify on your own host.

## Known limitations
Sessions are signed cookies (cannot be revoked server-side before expiry; suspended users are blocked on each request though). Resume parsing is rule-based and works best on conventional layouts; scanned PDFs need manual entry. Rate limiting uses per-process memory (use Redis for multi-worker production). Match scores are explainable heuristics, not a trained model.
