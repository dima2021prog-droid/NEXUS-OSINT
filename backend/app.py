from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from typing import Literal

app = FastAPI(title="NEXUS OSINT API", version="0.1.0")
# Restrict origins before production deployment.
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_credentials=False, allow_methods=["GET", "POST"], allow_headers=["*"])

Engine = Literal["sherlock", "maigret", "whatsmyname", "custom"]
class SearchRequest(BaseModel):
    username: str = Field(min_length=1, max_length=64, pattern=r"^[A-Za-z0-9._-]+$")
    engines: list[Engine] = Field(min_length=1, max_length=4)

@app.get("/api/health")
def health():
    return {"status": "ok", "service": "nexus-osint-api"}

@app.post("/api/search")
def search(payload: SearchRequest):
    # Safe scaffold: wire audited, rate-limited adapters to upstream public-source
    # rule sets before enabling live collection. Never accept arbitrary shell commands.
    raise HTTPException(status_code=501, detail="Search adapters are not configured yet. Install and configure reviewed upstream engines on a server you control.")
