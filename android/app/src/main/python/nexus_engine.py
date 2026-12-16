import contextlib
import csv
import io
import json
import sys
import tempfile
from pathlib import Path

def search(username):
    username = username.strip().lstrip("@")
    allowed = set("abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789._-")
    if not username or len(username) > 64 or any(ch not in allowed for ch in username):
        raise ValueError("Use 1–64 letters, numbers, dots, underscores or hyphens.")

    from sherlock_project import sherlock
    old_argv = sys.argv[:]
    stdout, stderr = io.StringIO(), io.StringIO()
    results = []
    try:
        with tempfile.TemporaryDirectory(prefix="nexus-") as tmp:
            sys.argv = ["sherlock", "--csv", "--folderoutput", tmp, "--timeout", "12", "--no-color", username]
            with contextlib.redirect_stdout(stdout), contextlib.redirect_stderr(stderr):
                try:
                    sherlock.main()
                except SystemExit as exc:
                    if exc.code not in (0, None):
                        raise RuntimeError("Sherlock exited with an error.")
            report = Path(tmp) / (username + ".csv")
            if not report.exists():
                detail = (stderr.getvalue() or stdout.getvalue())[-700:]
                raise RuntimeError("Sherlock did not create a report. " + detail)
            with report.open("r", encoding="utf-8-sig", newline="") as handle:
                for row in csv.DictReader(handle):
                    status = (row.get("exists") or "").strip().lower()
                    url = (row.get("url_user") or "").strip()
                    if status in {"claimed", "query status.claimed"} and url.startswith("https://"):
                        results.append({"site": (row.get("name") or "Public source").strip(),
                                        "url": url, "status": "FOUND"})
    finally:
        sys.argv = old_argv
    return json.dumps({"username": username, "count": len(results), "results": results,
                       "notice": "Matches are leads, not proof of account ownership or identity."})
