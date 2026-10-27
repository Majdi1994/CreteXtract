# CreteXtract — Deployment & Code Availability

> Release gate, 2026-10-27: production health reports `v0.1.9`, while this branch
> derives from historical `v0.1.0` source. Recover the deployed commit and review
> its source before using these deployment instructions. Existing tags must be
> preserved. Current evidence and operator requirements are recorded in
> [the reconciliation record](docs/releases/2026-10-27-reconciliation.md).

Concrete steps for deploy and paper-grade reliability.

---

## Step 1 — Clean repo + reproducible run ✓

- **Frontend:** `frontend/package.json` present; `npm run build` works.
- **Backend:** Start with `python server.py` from `minimal_modular/`; reads `PORT`, `JWT_SECRET`, `CORS_ORIGINS`, and API keys from environment (and `.env` if present).
- **Root:** `README.md` (install/run), `.env.example` (no secrets), `LICENSE` (MIT).
- **Backend:** `minimal_modular/.env.example` for local/production env vars.

---

## Step 2 — Deploy backend first

1. **Choose host:** Render, Railway, Fly.io, or DigitalOcean App Platform.
2. **Set environment variables:**
   - `PORT` (often set by host; e.g. 5007 or 10000)
   - `JWT_SECRET` (strong random string)
   - `CORS_ORIGINS` = `https://app.yourdomain.com` (no trailing slash; add multiple origins comma-separated if needed)
   - `DATALAB_API_KEY`, `LLM_PROVIDER`, and the relevant `*_API_KEY` for your LLM.
3. **Start command:** From repo root, e.g. `cd minimal_modular && pip install -r requirements.txt && python server.py` (or use a Procfile/start script that sets `PORT`).
4. **Confirm:** `GET https://api.yourdomain.com/health` returns 200 and `{"status":"ok",...}`.

---

## Step 3 — Deploy frontend

1. **Choose host:** Vercel or Netlify.
2. **Build:**
   - Install command: `npm ci`, using the committed `package-lock.json`
   - Build command: `npm run build`
   - Output directory: `dist`
   - Root: `frontend` (if repo root is parent of `frontend`).
3. **Environment variable:** `VITE_API_BASE_URL` = `https://api.yourdomain.com` (your backend URL).
4. **Verify:** Open the deployed app; it should call the backend and show data (e.g. Dashboard, Runs).

---

## Step 4 — Point Namecheap DNS

1. **App (frontend):**
   - Type: CNAME (or A if host gives an IP).
   - Host: `app` (or `www` if you prefer).
   - Target: Vercel/Netlify target (e.g. `cname.vercel-dns.com` or Netlify’s).

2. **API (backend):**
   - Type: CNAME or A.
   - Host: `api`.
   - Target: Backend host’s URL or IP.

3. **HTTPS:** Use the host’s SSL (Vercel/Netlify and most backend hosts provide it).

4. **CORS:** Backend already uses `CORS_ORIGINS`; set it to `https://app.yourdomain.com` so only your frontend domain can call the API.

---

## Step 5 — Paper-grade reliability

1. **GitHub:** Push repo; create a **Release** (e.g. v1.0.0) with a tag.
2. **Zenodo:** Link GitHub repo to Zenodo (https://zenodo.org); create a release or tag so Zenodo issues a DOI.
3. **Code availability statement (safe version):**

   > The source code and documentation are available at: (GitHub repository URL). A live web interface is available at: https://app.yourdomain.com. An archived release (DOI) is available at: (Zenodo DOI URL).

4. **Manuscript:** Use that sentence in Data Availability / Code Availability so reviewers and readers have both a live demo and a permanent snapshot.

---

## Answers to the 6 questions (template)

1. **Frontend build:** `cd frontend && npm install && npm run build`; output in `dist/`.
2. **Backend start:** `cd minimal_modular && python server.py`; config via env (see `.env.example`).
3. **`.env.example`:** Root and `minimal_modular/.env.example` (no secrets).
4. **README:** Root `README.md` has install/run for both frontend and backend.
5. **LICENSE:** MIT in repo root.
6. **Health:** `GET /health` returns 200 and `{"status":"ok"}`.

---

## Priority: fastest vs most robust

- **Fastest deploy:** Backend on Railway or Render (free tier), frontend on Vercel, single branch, minimal DNS. Use the steps above with minimal custom config.
- **Most robust/maintainable:** Backend on Fly.io or DO with persistent volume if you need to keep SQLite/uploads; custom domain from the start; GitHub Actions for build/tests; Zenodo DOI and releases for every paper-related version.

Once you choose **fastest** or **most robust**, you can get a step-by-step plan with exact Namecheap DNS records (e.g. CNAME `app` → Vercel, CNAME `api` → backend host).
