# CreteXtract v0.1.0 — Data Collection Platform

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
npm install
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
- **Frontend:** `frontend/package.json`, `npm install` then `npm run build` (or `npm run dev`).
- **Docs:** `minimal_modular/README.md` for extraction pipeline and CLI.

---

## Deployment (high-level)

1. **Backend:** Deploy to Render / Railway / Fly.io / DO App Platform. Set `PORT`, `JWT_SECRET`, `CORS_ORIGINS`, and API keys. Confirm `/health` returns 200.
2. **Frontend:** Deploy to Vercel or Netlify. Set `VITE_API_BASE_URL` to your backend URL. Build command: `npm run build`; output: `dist`.
3. **DNS:** Point `app.yourdomain.com` → frontend, `api.yourdomain.com` → backend. Use HTTPS.
4. **Paper-grade:** Archive a release on GitHub + Zenodo DOI. Use the "Code availability" statement in the manuscript (see below).

The release identifier is defined in `minimal_modular/version.py`. Git tag `v0.1.0` must reference the reviewed production commit that returns the same version from `/health`.

### Safe upgrade and rollback

1. Create a backup branch or tag from the production commit before upgrading.
2. Deploy a reviewed commit from `main`; do not deploy feature branches directly.
3. Preserve the existing persistent database/volume and take its provider-level snapshot before deployment.
4. Run `/health`, load `/config/llm-models`, and complete a one-PDF smoke test with Datalab cache reads enabled.
5. If the smoke test fails, redeploy the recorded backup commit without modifying the persistent volume.

The run-creation model dropdown starts with a curated offline catalog. The **Refresh latest models** control queries each configured provider through the backend, so API keys remain server-side. A successful provider refresh replaces that provider's fallback entries with its access-specific generation models. Every selected model still passes an exact endpoint preflight before Datalab processing.

---

## Code availability (for manuscript)

After you have a GitHub repo and (optionally) a Zenodo DOI:

> The source code and documentation are available at: (GitHub repository). A live web interface is available at: https://app.yourdomain.com. An archived release (DOI) is available at: (Zenodo DOI).

---

## License

MIT — see [LICENSE](LICENSE).
