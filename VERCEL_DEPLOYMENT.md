# Deploy HackPulse as one Vercel project

HackPulse is configured as one Vercel Services project. The frontend and FastAPI backend build from their own directories and share one deployment URL. Requests under `/api/` go to FastAPI; other requests go to the Vite frontend. The root `vercel.json` defines the services and routing.

## Import the project

1. Import `hk-1802/hackpulse` in Vercel as one project.
2. Keep the Root Directory at `./` (the repository root).
3. Choose the **Services** application preset when prompted. Do not import the frontend or backend as separate projects for this setup.
4. Add the environment variables below, then deploy.

## Environment variables

Set these for the Vercel project:

- `DATABASE_URL`: Supabase Postgres URI using the `postgresql+psycopg://` scheme. Use the Supavisor session pooler when needed for IPv4 compatibility.
- `SECRET_KEY`: a long, random secret.
- `ADMIN_EMAIL`: the first platform admin's email.
- `ADMIN_PASSWORD`: the first platform admin's password (at least 12 characters; this is checked by the one-time seed endpoint).
- `ADMIN_SETUP_SECRET`: a separate, long, random setup secret.
- `CORS_ORIGINS`: optional for the same-domain Services setup. The API defaults to localhost, but same-origin browser requests do not require CORS. If you later use a separate frontend domain, set this to that exact origin.

Never put database credentials or other secrets in frontend variables or commit them to GitHub. `VITE_API_URL` is not needed for the combined deployment: production frontend requests use the same origin, and `/api/` is routed to the backend.

## Create the first admin

After the deployment is ready, call this endpoint once, replacing the deployment URL and setup secret:

`POST https://YOUR-DEPLOYMENT-URL/api/admin/seed-admin?secret=YOUR_ADMIN_SETUP_SECRET`

Keep the setup secret private. Then sign in with the configured `ADMIN_EMAIL` and `ADMIN_PASSWORD`. The admin page can create additional admin accounts.

## College identity and privacy

The public-facing UI is branded for **Sri Ramachandra Faculty of Engineering & Technology**. No college email domain is assumed or enforced yet. Confirm the approved email domain and privacy notice before inviting students. Student interest forms store contact details and the student ID they provide for platform admins. A registration-link click does not confirm registration on the external event site.
