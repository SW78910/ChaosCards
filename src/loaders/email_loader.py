from __future__ import annotations
from typing import List, Dict
import csv
import pathlib

# Accepts -
# - TXT with one email per line
def load_emails(path: str) -> List[Dict[str, str]]:
    p = pathlib.Path(path)
    if not p.exists():
        raise FileNotFoundError(f"Emails file not found: {path}")

    emails: List[Dict[str, str]] = []
    with p.open("r", encoding="utf-8") as f:
        for line in f:
            email = line.strip()
            if email and not email.startswith("#"):
                emails.append({"email": email})

    if not emails:
        raise ValueError("No emails found in file.")
    return emails
