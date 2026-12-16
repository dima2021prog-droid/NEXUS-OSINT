# NEXUS OSINT

Mobile-first OSINT username search interface with a modular backend design for public-profile discovery.

## Current MVP
- Responsive, installable PWA interface.
- Username search form and engine selection (Sherlock, Maigret, WhatsMyName).
- Results view with source attribution, status, profile URL and confidence notes.
- Backend API contract and safe placeholder adapter.
- No credential collection, breached-data search, account access, or private-person tracking.

## Architecture
- `frontend/`: static mobile-first PWA (GitHub Pages compatible).
- `backend/`: FastAPI service; run separately from GitHub Pages.
- `.github/workflows/`: deploy frontend to GitHub Pages.

GitHub Pages hosts static files only. Python search engines must run on a separate server you control; do not put API keys or private data in the frontend.

## Run frontend locally
Open `frontend/index.html` in a browser, or serve the folder:
```bash
cd frontend
python -m http.server 8080
```

## Run API locally
```bash
cd backend
python -m venv .venv
# activate the virtual environment, then:
pip install -r requirements.txt
uvicorn app:app --reload
```

Set the frontend API URL in `frontend/config.js` when deploying a backend.

## Search engine integrations
The project reserves adapters for upstream projects:
- Sherlock: https://github.com/sherlock-project/sherlock
- Maigret: https://github.com/soxoj/maigret
- WhatsMyName: https://github.com/WebBreacher/WhatsMyName

Respect upstream licenses, terms of service, rate limits, and applicable law. Use only public profile pages and official rule sets. Results are leads, not proof that two accounts belong to the same person.

## Deployment
Enable GitHub Pages in repository Settings → Pages → GitHub Actions. The workflow in `.github/workflows/pages.yml` deploys the frontend.
