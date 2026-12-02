# HackPulse deployment: Vercel + Render + Supabase

The current app is a React/Vite frontend plus a FastAPI backend. Deploy the frontend to Vercel, the API to Render, and use Supabase Postgres for persistent data. You do not need to buy a domain first: Vercel gives you a `*.vercel.app` address.

## 1. Put the project on GitHub

1. Create a GitHub repository and upload the contents of this `hackpulse` folder.
2. Keep `frontend/`, `backend/`, `render.yaml`, and this guide in the repository root.

## 2. Create the database

1. Create a Supabase project.
2. Open Project Settings → Database and copy the connection string for the database.
3. Use the URI/connection string in Render as `DATABASE_URL`. Since this project uses psycopg 3, make sure the URL begins with `postgresql+psycopg://`. If Supabase gives you `postgresql://`, change only the prefix to `postgresql+psycopg://`.
4. Keep the database password private. Never put it in frontend environment variables or commit it to GitHub.

## 3. Deploy the API on Render

1. In Render, choose New → Blueprint and connect the GitHub repository (Render will read `render.yaml`). Alternatively create a Python Web Service with root directory `backend`.
2. Set these environment variables:
   - `DATABASE_URL`: Supabase connection string using `postgresql+psycopg://`.
   - `CORS_ORIGINS`: your Vercel site origin, e.g. `https://hackpulse-yourteam.vercel.app` (no trailing slash). You can add comma-separated origins if needed.
   - `ADMIN_EMAIL`: the real platform administrator email.
   - `ADMIN_PASSWORD`: a unique strong password (at least 12 characters).
   - `ADMIN_SETUP_SECRET`: use a separate strong random secret.
   - `SECRET_KEY`: use a long random secret. Render can generate one if using the Blueprint.
3. Deploy and copy the API service URL, e.g. `https://hackpulse-api.onrender.com`.

## 4. Deploy the frontend on Vercel

1. In Vercel, choose Add New → Project and import the GitHub repository.
2. Set **Root Directory** to `frontend`.
3. Framework preset: Vite. Build command: `npm run build`. Output directory: `dist`.
4. Add environment variable `VITE_API_URL` with the Render API URL, e.g. `https://hackpulse-api.onrender.com` (no trailing slash).
5. Deploy. Vercel provides a free `*.vercel.app` URL; no custom domain is required.
6. Copy the final Vercel URL and update Render's `CORS_ORIGINS` to that exact origin, then redeploy/restart the API.

## 5. Create the first administrator

After the API is deployed, call this endpoint once, replacing the URL and secret:

`POST https://YOUR-API-URL/api/admin/seed-admin?secret=YOUR_ADMIN_SETUP_SECRET`

The endpoint is a POST. Do not share the setup secret. Then log in using the `ADMIN_EMAIL` and `ADMIN_PASSWORD` configured on Render. If the deployed backend's seed route differs, check `/docs` on the API service.

## 6. College identity and email domain

The public-facing UI is branded for **Sri Ramachandra Faculty of Engineering & Technology**. No college email domain is assumed or enforced yet. Until the college confirms an official student email domain, keep signup open only to invited/test users or manually moderate accounts and organisers. Do not invent a domain or use a guessed suffix.

## Important production checks before inviting students

- Confirm the college's approved email domain and privacy notice.
- Use HTTPS (Vercel and Render provide it).
- Keep organiser publishing behind admin approval.
- Student-level engagement attribution is opt-in; organisers receive aggregate analytics rather than named browsing histories.
- A registration-link click is not proof of completed registration on Unstop/Devfolio/Google Forms.
- Configure database backups, monitoring, rate limits, email verification and password reset before wider release.
- The free Render service may sleep when idle, so the first API request after inactivity can be slow. Check current provider limits before launch.
