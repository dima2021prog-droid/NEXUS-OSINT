# NEXUS OSINT

Mobile-first public username lookup. The frontend is a PWA; the API runs separately.

## Live engine: Sherlock

The backend now invokes the official Sherlock CLI in a temporary directory, reads its CSV report, and returns only public HTTPS profile URLs marked as found. It does not collect credentials, query breached-data dumps, attempt account access, or infer that two accounts belong to the same person.

Upstream: https://github.com/sherlock-project/sherlock

## Run the API locally

Python 3.10+ is recommended.

```bash
cd backend
python -m venv .venv
# activate the environment
pip install -r requirements.txt
uvicorn app:app --host 0.0.0.0 --port 8000
```

Health check: `http://localhost:8000/api/health`

Example request:

```bash
curl -X POST http://localhost:8000/api/search \
  -H "Content-Type: application/json" \
  -d '{"username":"example_user","engines":["sherlock"]}'
```

## Docker

```bash
cd backend
docker build -t nexus-osint-api .
docker run --rm -p 8000:8000 \
  -e CORS_ORIGINS="http://localhost:8080,https://YOUR-USERNAME.github.io" \
  nexus-osint-api
```

For production, set `CORS_ORIGINS` to the exact frontend origin(s), configure HTTPS and a reverse proxy, and apply network-level rate limiting. Do not expose this API without rate limits. GitHub Pages serves only the static frontend; it does not run Python.

## Frontend connection

Set `API_BASE_URL` in `frontend/config.js` to the deployed API origin, for example `https://api.example.com` (no trailing slash). Do not put secrets in frontend files.

## Current engine support

- Sherlock: implemented.
- Maigret: reserved in the interface; adapter not yet implemented.
- WhatsMyName: reserved in the interface; adapter not yet implemented.

Searches can take up to a few minutes and may be incomplete due to site rate limits, blocks, or network failures. Results are leads, not proof of identity. Respect site terms, upstream licenses, rate limits, and applicable law.


## Run a search with GitHub Actions (no separate server)

1. Open the repository's **Actions** tab.
2. Select **NEXUS OSINT username search**.
3. Press **Run workflow**, enter a public username, and confirm.
4. Open the finished run and download the **nexus-osint-results** artifact. It contains `results.json` and Sherlock's CSV report.

This is a manual, one-search-per-run workflow. GitHub Actions does not provide a permanent API for the mobile page, so the page cannot start a workflow and receive results automatically without an authenticated backend or a carefully configured GitHub App/token service. Never put a personal access token in frontend JavaScript or a public repository.

The workflow validates the username, runs Sherlock with a time limit, and keeps the result artifact for 3 days. A match is only a lead, not proof of identity.
