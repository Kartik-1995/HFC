# Deploying the frontend on Vercel

Vercel serves **only the frontend** (React app). The API (FastAPI) does not run on Vercel, so `/api/*` requests must go to a backend you host elsewhere.

## Why you see "Not Found" (404) on Vercel

- Locally, Vite proxies `/api` to `http://127.0.0.1:8000`, so API calls work.
- On Vercel there is no proxy: the browser requests `https://your-app.vercel.app/api/...`, and Vercel has no backend for that path, so it returns **404 Not Found**.

## Fix: point the frontend to your backend

1. **Deploy the API** somewhere that exposes a public URL (e.g. Railway, Render, Fly.io, or a VPS). Run the FastAPI app (e.g. `uvicorn api.server:app --host 0.0.0.0 --port 8000`) and note the base URL (e.g. `https://your-api.railway.app`).

2. **In the Vercel project**, go to **Settings → Environment Variables** and add:
   - **Name:** `VITE_API_URL`
   - **Value:** your API base URL **without** a trailing slash (e.g. `https://your-api.railway.app`)
   - Apply to **Production** (and Preview if you use preview deployments).

3. **Redeploy** the frontend so the new env var is baked into the build. The app will then call `https://your-api.railway.app/api/candidates`, etc., instead of `/api/candidates`.

4. **On the backend** (where FastAPI runs), set **CORS** so the Vercel origin is allowed:
   - **Name:** `CORS_ORIGINS`
   - **Value:** your Vercel app URL(s), comma-separated (e.g. `https://your-app.vercel.app,https://your-app-*.vercel.app`)

   If `CORS_ORIGINS` is not set, the API only allows `http://localhost:5173` and `http://127.0.0.1:5173`.

## Summary

| Where        | What to set |
|-------------|-------------|
| **Vercel**  | `VITE_API_URL` = your backend base URL (e.g. `https://your-api.railway.app`) |
| **Backend** | `CORS_ORIGINS` = your Vercel URL(s) (e.g. `https://your-app.vercel.app`) |

After that, the frontend on Vercel will talk to your deployed API and the "Not Found" errors for `/api/*` will stop.
