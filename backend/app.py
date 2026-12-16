import asyncio
import csv
import os
import re
import shutil
import tempfile
from pathlib import Path
from typing import Literal

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

app = FastAPI(title="NEXUS OSINT API", version="0.3.0")

default_origins = ["https://dima2021prog-droid.github.io"]
origins = [item.strip() for item in os.getenv("CORS_ORIGINS", ",".join(default_origins)).split(",") if item.strip()]
app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=False,
    allow_methods=["GET", "POST"],
    allow_headers=["Content-Type"],
)

Engine = Literal["sherlock"]
USERNAME_RE = re.compile(r"^[A-Za-z0-9._-]{1,64}$")
SEARCH_LOCK = asyncio.Semaphore(1)
SEARCH_TIMEOUT = int(os.getenv("SEARCH_TIMEOUT_SECONDS", "150"))


class SearchRequest(BaseModel):
    username: str = Field(min_length=1, max_length=64, pattern=r"^[A-Za-z0-9._-]+$")
    engines: list[Engine] = Field(default=["sherlock"], min_length=1, max_length=1)


async def run_sherlock(username: str) -> list[dict]:
    executable = shutil.which("sherlock")
    if not executable:
        raise RuntimeError("Sherlock is not installed on this server.")

    with tempfile.TemporaryDirectory(prefix="nexus-sherlock-") as tmp:
        command = [
            executable, "--csv", "--folderoutput", tmp,
            "--timeout", "15", "--no-color", username,
        ]
        process = await asyncio.create_subprocess_exec(
            *command,
            cwd=tmp,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE,
        )
        try:
            stdout, stderr = await asyncio.wait_for(
                process.communicate(), timeout=SEARCH_TIMEOUT
            )
        except asyncio.TimeoutError:
            process.kill()
            await process.wait()
            raise

        report = Path(tmp) / f"{username}.csv"
        if process.returncode != 0:
            details = (stderr or stdout).decode("utf-8", errors="replace")[-1200:]
            raise RuntimeError(f"Sherlock failed (exit {process.returncode}). {details}")
        if not report.exists():
            raise RuntimeError("Sherlock completed without producing a CSV report.")

        results = []
        with report.open("r", encoding="utf-8-sig", newline="") as handle:
            for row in csv.DictReader(handle):
                status = (row.get("exists") or "").strip().lower()
                profile_url = (row.get("url_user") or "").strip()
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
    return {
        "status": "ok",
        "service": "nexus-osint-api",
        "engines": {"sherlock": shutil.which("sherlock") is not None},
    }


@app.post("/api/search")
async def search(payload: SearchRequest):
    username = payload.username.strip()
    if not USERNAME_RE.fullmatch(username):
        raise HTTPException(status_code=422, detail="Use 1–64 letters, digits, dots, underscores or hyphens.")

    async with SEARCH_LOCK:
        try:
            results = await run_sherlock(username)
        except asyncio.TimeoutError:
            raise HTTPException(status_code=504, detail="Search timed out. Try again later.")
        except RuntimeError as exc:
            raise HTTPException(status_code=503, detail=str(exc))

    return {
        "username": username,
        "engines": ["sherlock"],
        "results": results,
        "count": len(results),
        "notice": "A match is only a lead. It does not prove account ownership or identity.",
    }
