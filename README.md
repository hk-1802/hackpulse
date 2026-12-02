# HackPulse — College Hackathon Broadcasting Platform

A working MVP for a college hackathon discovery portal. Organisers publish event details and an external registration URL; students discover events and continue registration on Unstop, Devfolio, Google Forms, or another organiser-selected site.

## Included

- Student and organiser accounts with role-based access.
- Organiser dashboard to submit hackathon listings.
- Admin approval queue before listings become public.
- Public discovery feed, search, category and mode filters.
- Hackathon detail pages with external registration hand-off.
- Engagement analytics: views and registration-link clicks.
- Optional student-level engagement attribution. It is OFF by default and only associated with a student account when they explicitly opt in at signup. Organisers see aggregate department counts, not individual student browsing histories.
- Responsive dark UI for desktop and mobile.

## Run with Docker (recommended)

1. Install Docker Desktop.
2. From this folder run:

   ```bash
   docker compose up --build
   ```

3. Open the website at http://localhost:5173
4. API docs are at http://localhost:8000/docs
5. Create the first admin by calling this once:

   ```bash
   curl -X POST 'http://localhost:8000/api/admin/seed-admin?secret=local-admin-setup-change-me'
   ```

   The local demo admin credentials are configured in `docker-compose.yml`:
   - Email: `admin@college.edu`
   - Password: `ChangeThisAdminPassword123!`

   Change these before using the site with real students. The seed endpoint only creates the admin once.

## Run without Docker

Backend (Python 3.11+):

```bash
cd backend
python -m venv .venv
# Windows: .venv\\Scripts\\activate
# macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload
```

Frontend (Node 20+):

```bash
cd frontend
npm install
npm run dev
```

The frontend expects the API at `http://localhost:8000`. Set `VITE_API_URL` if it is elsewhere.

## First use

1. Sign up as an organiser.
2. Submit a hackathon with its external registration URL.
3. Log in as the admin and approve it at `/admin`.
4. Open `/explore` to see the published listing.
5. Sign up as a student and explore the listing.
6. Click “Go to registration” to open the external registration page.

## Important behaviour and limitations

- HackPulse tracks listing views for signed-in users and link clicks for visitors who use the platform's registration button. It cannot confirm that a student completed registration on an external website. The organiser dashboard labels these as link clicks, not completed registrations.
- Student-level attribution is optional and consent-based. Without consent, engagement is counted only in aggregate. Organisers do not get a list of individual students who clicked.
- Email verification, password reset emails, file uploads, CSV export, notifications, and production hosting are not configured in this MVP. Poster images are currently supplied as image URLs.
- For production, configure HTTPS, a strong random `SECRET_KEY`, a real college admin email/password, backups, rate limiting, email verification, and your college's privacy/retention policy. Do not use the demo credentials in production.
- The local college domain restriction is not enforced yet because the correct college email domain has not been provided.

## API overview

- `POST /api/auth/register`, `POST /api/auth/login`, `GET /api/auth/me`
- `GET /api/hackathons`, `GET /api/hackathons/{id}`
- `POST /api/hackathons/{id}/track/{view|click}`
- `GET /api/hackathons/{id}/go`
- `POST /api/organiser/hackathons`, `GET /api/organiser/hackathons`
- `GET /api/organiser/hackathons/{id}/analytics`
- `GET /api/admin/pending`, `POST /api/admin/hackathons/{id}/{approve|reject}`

## Deploy online (Vercel)

The frontend is configured for Vercel SPA routing in `frontend/vercel.json`. Since the project currently uses a separate FastAPI backend, deploy the frontend and FastAPI API as separate Vercel projects, with Supabase Postgres as the database. A custom domain is not required; Vercel supplies a `*.vercel.app` address. Follow `VERCEL_DEPLOYMENT.md` for the exact steps and environment variables.

The interface is branded for **Sri Ramachandra Faculty of Engineering & Technology**. No college email domain is assumed; add an approved domain only after the college confirms it.

