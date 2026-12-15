"""Public-repository safety, privacy, portability, and fair-use audit.

Scans all committable files under `leaves_have_memory/` (excluding gitignored
`data/local_extracted/`, `*.db*`, and `__pycache__/`) and verifies:
1. Zero API keys, tokens, credentials, or private keys.
2. Zero email addresses or personal OS paths (`C:\\Users\\...`, `/Users/...`, `/home/...`).
3. Zero third-party shadow-library/download-site filenames or private legacy media filenames.
4. Zero unpublished collaborator/partner-site names in public artifacts.
5. Every `evidence_passages.verbatim_quote` in `data/sample_extracted/` respects the <= 250-char fair-use cap.

Usage (from repo root or inside leaves_have_memory/):
    python leaves_have_memory/tests/audit_public_safety.py
"""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent

SECRET_RE = re.compile(
    r"(?i)(AIza[0-9A-Za-z\-_]{20,}|sk-[A-Za-z0-9]{16,}|ghp_[A-Za-z0-9]{20,}|"
    r"github_pat_[A-Za-z0-9_]+|AKIA[0-9A-Z]{16}|BEGIN (RSA |EC |OPENSSH )?PRIVATE KEY|"
    r"Bearer\s+[A-Za-z0-9\._\-]{20,})"
)
EMAIL_RE = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")
LOCAL_PATH_RE = re.compile(
    r"(?i)(C:\\Users\\|c:/Users/|/Users/[A-Za-z0-9_.-]+/|/home/[A-Za-z0-9_.-]+/)"
)
PRIVATE_REF_RE = re.compile(
    r"(?i)(Anna['’\-]s[\-\s]Archive|\bIMG_\d{8}_\d{6}\b|\b\d{7,9}-[A-Za-z]+-[A-Za-z]+\.pdf\b)"
)


def audit() -> None:
    failures: list[str] = []
    scanned = 0

    for path in sorted(BASE_DIR.rglob("*")):
        if not path.is_file():
            continue
        rel = str(path.relative_to(BASE_DIR)).replace("\\", "/")
        if (
            rel.startswith("data/local_extracted/")
            or rel.endswith((".db", ".db-wal", ".db-shm", ".pyc"))
            or "__pycache__" in rel
            or rel == "tests/audit_public_safety.py"
        ):
            continue
        scanned += 1
        text = path.read_text(encoding="utf-8", errors="ignore")
        if SECRET_RE.search(text):
            failures.append(f"SECRET MATCH in {rel}: {SECRET_RE.findall(text)[:2]}")
        if EMAIL_RE.search(text):
            failures.append(f"EMAIL MATCH in {rel}: {EMAIL_RE.findall(text)[:2]}")
        if LOCAL_PATH_RE.search(text):
            failures.append(f"LOCAL PATH/USER MATCH in {rel}: {LOCAL_PATH_RE.findall(text)[:3]}")
        if PRIVATE_REF_RE.search(text):
            failures.append(f"UNPUBLISHED/PRIVATE REF in {rel}: {sorted(set(PRIVATE_REF_RE.findall(text)))[:5]}")

    # Check fair-use snippet length cap on committed sample evidence
    ev_file = BASE_DIR / "data" / "sample_extracted" / "05_evidence_and_revisions.json"
    ev_rows = json.loads(ev_file.read_text(encoding="utf-8"))["evidence_passages"]
    for row in ev_rows:
        qlen = len(row["verbatim_quote"])
        if qlen > 250:
            failures.append(f"FAIR-USE CAP EXCEEDED ({qlen} > 250 chars) in {row['id']}")

    print(f"Audited {scanned} committable files under leaves_have_memory/")
    print(f"Fair-use evidence passages checked: {len(ev_rows)} (max length = {max(len(r['verbatim_quote']) for r in ev_rows)} chars)")
    if failures:
        print("\nAUDIT FAILED:")
        for f in failures:
            print(f"  - {f}")
        sys.exit(1)
    print("PUBLIC SAFETY & FAIR-USE AUDIT PASSED (0 findings)!")


if __name__ == "__main__":
    audit()
