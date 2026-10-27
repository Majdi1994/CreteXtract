# CreteXtract v0.1.0 — Data Collection Platform

> Repository reconciliation, 2026-10-27: public production health reports `v0.1.9`.
> This branch contains historical `v0.1.0` source and release-check repairs.
> Recover and review the deployed source commit before merging or deploying this branch.
> Preserve the existing `v0.1.0` tag at `7335e006c50b060c1370f5e1109c47ab6d451044`.
> See [the release evidence and remaining gates](docs/releases/2026-10-27-reconciliation.md).

Structured data extraction from PDFs and the web: schema-driven extraction, row-count control, validation, and a web UI.

**Stack:** Flask backend (Python) + React/Vite frontend (TypeScript).

---

## Quick start (local)

### 1. Backend

```bash
cd minimal_modular
cp .env.example .env
# Edit .env: set API keys (e.g. GEMINI_API_KEY, DATALAB_API_KEY)
pip install -r requirements.txt
python server.py
```

- API: **http://localhost:5007**
- Health: **http://localhost:5007/health**

The health response identifies the running release through `version: "v0.1.0"` and `semver: "0.1.0"`.

### 2. Frontend

```bash
cd frontend
cp .env.example .env
# Optional: set VITE_API_BASE_URL=http://localhost:5007 (default)
npm ci
npm run build
npm run dev
```

- App: **http://localhost:5173** (dev) or serve `dist/` after `npm run build`.

---

## Environment variables

### Backend (`minimal_modular/.env`)

See `minimal_modular/.env.example`. Main ones:

| Variable | Description |
|----------|-------------|
| `JWT_SECRET` | Secret for auth tokens (required in production) |
| `PORT` | Server port (default `5007`) |
| `CORS_ORIGINS` | Allowed origins, comma-separated (e.g. `https://app.yourdomain.com`) |
| `DATALAB_API_KEY` | PDF conversion (Surya) |
| `LLM_PROVIDER` | `openai` / `gemini` / `anthropic` / `deepseek` |
| `OPENAI_MODEL` | Default OpenAI model ID (for example `gpt-5.6-terra`) |
| `GEMINI_MODEL` | Default Gemini model ID (for example `gemini-3.1-pro-preview`) |
| `MODEL_DISCOVERY_LIMIT_PER_PROVIDER` | Maximum live catalog entries shown per provider after an explicit refresh (default `20`) |
| `*_API_KEY` | Provider API keys as needed |
| `SKIP_LLM_PREFLIGHT` | Keep `0` in production so model access is checked before Datalab processing |
| `SCHEMA_SHEET_NAME` | Optional explicit schema-sheet override; otherwise the widest populated first row is selected |

### Frontend (`frontend/.env`)

| Variable | Description |
|----------|-------------|
| `VITE_API_BASE_URL` | Backend API URL (e.g. `https://api.yourdomain.com`) |

---

## Install / run (reproducible)

- **Backend:** `minimal_modular/requirements.txt`, start with `python server.py` (or `PORT=5007 python server.py`).
- **Frontend:** `frontend/package.json` and `frontend/package-lock.json`, `npm ci` then `npm run build` (or `npm run dev`).
- **Docs:** `minimal_modular/README.md` for extraction pipeline and CLI.

---

## Deployment (high-level)

1. **Backend:** Deploy to Render / Railway / Fly.io / DO App Platform. Set `PORT`, `JWT_SECRET`, `CORS_ORIGINS`, and API keys. Confirm `/health` returns 200.
2. **Frontend:** Deploy to Vercel or Netlify. Set `VITE_API_BASE_URL` to your backend URL. Build command: `npm run build`; output: `dist`.
3. **DNS:** Point `app.yourdomain.com` → frontend, `api.yourdomain.com` → backend. Use HTTPS.
4. **Paper-grade:** Archive a release on GitHub + Zenodo DOI. Use the "Code availability" statement in the manuscript (see below).

The release identifier is defined in `minimal_modular/version.py`. The existing `v0.1.0` tag is immutable historical provenance. Once production source is recovered, any changed release must receive its own version and tag after review. A health version alone does not identify the deployed source commit.

### Safe upgrade and rollback

1. Recover the actual deployed source commit and any uncommitted production changes; reconcile them through review before selecting a candidate.
2. Record the current deployment artifact and take a provider-level snapshot of the persistent database and volume. Verify recovery on a copy.
3. Revoke exposed credentials and update every active credential source. User configuration overrides global configuration, which overrides environment variables.
4. Validate production startup settings, the frontend API URL, health, database access, authenticated provider refresh, and one cached plus one uncached single-PDF smoke test on the exact candidate.
5. Merge and deploy only after the recorded gates pass. Use a version above the deployed version for changed release code; preserve existing tags.
6. If post-deployment verification fails, restore the recorded current-production artifact using the verified recovery procedure. The August backup commit is not a verified rollback target for the observed `v0.1.9` deployment.

The run-creation model dropdown starts with a curated offline catalog. The **Refresh latest models** control queries each configured provider through the backend, so API keys remain server-side. A successful provider refresh replaces that provider's fallback entries with its access-specific generation models. Every selected model still passes an exact endpoint preflight before Datalab processing.

---

## Code availability (for manuscript)

After you have a GitHub repo and (optionally) a Zenodo DOI:

> The source code and documentation are available at: (GitHub repository). A live web interface is available at: https://app.yourdomain.com. An archived release (DOI) is available at: (Zenodo DOI).

---

## License

MIT — see [LICENSE](LICENSE).
