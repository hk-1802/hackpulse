# HackPulse — College Hackathon Broadcasting Platform

A working MVP for a college hackathon discovery portal. The platform admin publishes hackathons; students discover events, submit contact details to view full information, and continue registration on the external event site.

## Included

- Student accounts; only admins can publish hackathon listings.
- Admin dashboard for student interest; event listings can be published, edited, and deleted in the organiser studio.
- Public discovery feed with compact event cards, search, a mode filter, and sorting by event date, name, or student interest submissions.
- Students see full event details after opening a card. They submit name, email, phone and student ID only when they choose to continue to the external registration site.
- Admins can edit or delete any hackathon. Deletion also removes that event's student interest records.
- Engagement analytics: views and registration-link clicks.
- Optional engagement attribution remains off unless a student explicitly opts in. Only platform admins can view contact details submitted through the interest form.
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
# Optional: copy the root .env.example to .env and set DATABASE_URL to your Supabase Postgres URI.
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

1. Create the first admin using the setup endpoint above.
2. Log in as the admin and open `/organiser` to publish a hackathon. Public lists and event details can take up to a minute to reflect edits while cached responses refresh.
3. Open `/explore` as a student and select a hackathon card.
4. Open a card to view full details.
5. Use the external registration button, submit the student interest form, and continue to the event site.

## Important behaviour and limitations

- Student interest submissions contain contact details and a student ID and are visible only to platform admins. The form explains this before submission, at the external-registration step.
- HackPulse records external registration-link clicks but cannot confirm that a student completed registration on the external event site.
- Email verification, password reset emails, file uploads, CSV export, notifications, and production hosting are not configured in this MVP. Poster images are currently supplied as image URLs.
- For production, configure HTTPS, a strong random `SECRET_KEY`, a real college admin email/password, backups, rate limiting, email verification, and your college's privacy/retention policy. Do not use the demo credentials in production.
- The local college domain restriction is not enforced yet because the correct college email domain has not been provided.

## API overview

- `POST /api/auth/login`, `GET /api/auth/me` (admin login only; account creation is disabled)
- `GET /api/hackathons`, `GET /api/hackathons/{id}` (external URL is withheld until the interest form is submitted)
- `POST /api/hackathons/{id}/interest?continue_to_registration=true` saves a consented submission and returns the registration URL in one request. Clients can also submit without that flag and pass the returned token to `GET /api/hackathons/{id}/go` using `X-Interest-Token`.
- `POST`, `GET`, `PUT`, `DELETE /api/organiser/hackathons` (admin only)
- `GET /api/admin/interests?limit=50&offset=0` returns a page of student records, `has_more`, and event names for the filter. Pass `hackathon_title` to filter across all pages. Omitting `limit` returns the original array. Admin access is required.
- `GET /api/organiser/hackathons/{id}/analytics` (admin only)

## Deploy online (Vercel)

The root `vercel.json` configures the frontend and FastAPI backend as one Vercel Services project, with Supabase Postgres as the database. A custom domain is not required; Vercel supplies a `*.vercel.app` address. Follow `VERCEL_DEPLOYMENT.md` for the setup steps and environment variables.

The interface is branded for **Sri Ramachandra Faculty of Engineering & Technology**. No college email domain is assumed; add an approved domain only after the college confirms it.



