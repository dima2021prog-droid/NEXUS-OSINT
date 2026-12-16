import asyncio
import csv
import os
import re
import shutil
import subprocess
import tempfile
from pathlib import Path
from typing import Literal

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

app = FastAPI(title="NEXUS OSINT API", version="0.2.0")

origins = [item.strip() for item in os.getenv("CORS_ORIGINS", "").split(",") if item.strip()]
app.add_middleware(
    CORSMiddleware,
    allow_origins=origins or ["http://localhost:8080", "http://127.0.0.1:8080"],
    allow_credentials=False,
    allow_methods=["GET", "POST"],
    allow_headers=["Content-Type"],
)

Engine = Literal["sherlock", "maigret", "whatsmyname", "custom"]
USERNAME_RE = re.compile(r"^[A-Za-z0-9._-]{1,64}$")
SEARCH_LOCK = asyncio.Semaphore(1)
SEARCH_TIMEOUT = int(os.getenv("SEARCH_TIMEOUT_SECONDS", "150"))


class SearchRequest(BaseModel):
    username: str = Field(min_length=1, max_length=64, pattern=r"^[A-Za-z0-9._-]+$")
    engines: list[Engine] = Field(default=["sherlock"], min_length=1, max_length=4)


def run_sherlock(username: str) -> list[dict]:
    executable = shutil.which("sherlock")
    if not executable:
        raise RuntimeError("Sherlock is not installed on this server.")

    with tempfile.TemporaryDirectory(prefix="nexus-sherlock-") as tmp:
        command = [
            executable,
            "--csv",
            "--folderoutput", tmp,
            "--timeout", "15",
            "--no-color",
            username,
        ]
        completed = subprocess.run(
            command,
            cwd=tmp,
            capture_output=True,
            text=True,
            timeout=SEARCH_TIMEOUT,
            check=False,
        )

        report = Path(tmp) / f"{username}.csv"
        if not report.exists():
            details = (completed.stderr or completed.stdout or "No CSV report generated")[-1200:]
            raise RuntimeError(f"Sherlock did not produce a report. {details}")

        results = []
        with report.open("r", encoding="utf-8-sig", newline="") as handle:
            for row in csv.DictReader(handle):
                status = (row.get("exists") or "").strip().lower()
                profile_url = (row.get("url_user") or "").strip()
                # Only emit confirmed public profile URLs; never return raw response bodies.
                if status in {"claimed", "query status.claimed"} and profile_url.startswith("https://"):
                    results.append({
                        "engine": "sherlock",
                        "site": (row.get("name") or "Unknown").strip(),
                        "url": profile_url,
                        "status": "found",
                    })
        return results


@app.get("/api/health")
def health():
    return {"status": "ok", "service": "nexus-osint-api", "engines": {"sherlock": shutil.which("sherlock") is not None}}


@app.post("/api/search")
async def search(payload: SearchRequest):
    username = payload.username.strip()
    if not USERNAME_RE.fullmatch(username):
        raise HTTPException(status_code=422, detail="Use 1–64 letters, digits, dots, underscores or hyphens.")

    if "sherlock" not in payload.engines:
        raise HTTPException(status_code=501, detail="Currently available engine: Sherlock. Maigret and WhatsMyName are planned.")

    async with SEARCH_LOCK:
        try:
            results = await asyncio.wait_for(
                asyncio.to_thread(run_sherlock, username),
                timeout=SEARCH_TIMEOUT + 10,
            )
        except asyncio.TimeoutError:
            raise HTTPException(status_code=504, detail="Search timed out. Try again later.")
        except subprocess.TimeoutExpired:
            raise HTTPException(status_code=504, detail="Sherlock exceeded its time limit.")
        except RuntimeError as exc:
            raise HTTPException(status_code=503, detail=str(exc))

    return {
        "username": username,
        "engines": ["sherlock"],
        "results": results,
        "count": len(results),
        "notice": "A match is only a lead. It does not prove account ownership or identity.",
    }
