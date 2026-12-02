# HackPulse deployment: Vercel + Supabase

HackPulse uses a React/Vite frontend, a FastAPI backend, and Supabase Postgres. Deploy the frontend and API as separate Vercel projects from this GitHub repository. No Render service is needed.

## 1. Create the Supabase database

1. Create a Supabase project and open **Project Settings > Database**.
2. Copy a Postgres connection string suitable for serverless hosting (Supavisor session pooler is a good default for a Python API deployed on Vercel).
3. In the connection string, use the `postgresql+psycopg://` scheme required by this backend. Keep the password private. Do not put it in frontend variables or commit it to GitHub.
4. The API creates the app tables when it starts. The database will start empty.

## 2. Deploy the FastAPI backend on Vercel

1. In Vercel, import `hk-1802/hackpulse` as a new project.
2. Set **Root Directory** to `backend` and deploy. Vercel detects the FastAPI app in `app/main.py` and installs packages from `requirements.txt`.
3. Add these environment variables to the API project (Production, and Preview if you use preview deployments):
   - `DATABASE_URL`: the Supabase Postgres URI using `postgresql+psycopg://`.
   - `SECRET_KEY`: a long, random secret. Generate one in your password manager or with a secure random generator; do not reuse the demo value.
   - `CORS_ORIGINS`: the exact frontend URL, for example `https://your-frontend.vercel.app` (no trailing slash).
   - `ADMIN_EMAIL`: your platform administrator email.
   - `ADMIN_PASSWORD`: a unique password of at least 12 characters.
   - `ADMIN_SETUP_SECRET`: a separate, long random secret.
4. Redeploy the API after setting the variables. Copy its Vercel deployment URL.

## 3. Deploy the frontend on Vercel

1. Import the same GitHub repository as another Vercel project.
2. Set **Root Directory** to `frontend`. Use the Vite preset, build command `npm run build`, and output directory `dist`.
3. Add `VITE_API_URL` set to the API project's Vercel URL (no trailing slash).
4. Deploy, then copy the frontend URL. Add that exact URL to the API project's `CORS_ORIGINS` and redeploy the API.

## 4. Create the first administrator

After the API is deployed, call this endpoint once, replacing the API URL and setup secret:

`POST https://YOUR-API-URL/api/admin/seed-admin?secret=YOUR_ADMIN_SETUP_SECRET`

Do not share the setup secret. Then sign in using the `ADMIN_EMAIL` and `ADMIN_PASSWORD` configured on the API project.

## College identity and privacy

The public-facing UI is branded for **Sri Ramachandra Faculty of Engineering & Technology**. No college email domain is assumed or enforced yet. Confirm the approved email domain and privacy notice before inviting students. Student-level engagement attribution is opt-in; organisers receive aggregate analytics rather than named browsing histories. A registration-link click is not proof of completed registration on Unstop/Devfolio/Google Forms.

