from __future__ import annotations
from typing import Dict, List
from urllib.parse import urlparse
import re
import pathlib


# Supported input formats per line in your proxy file -
# 1) http://user:pass@host:port
# 2) socks5://user:pass@host:port
# 3) host:port
# 4) host:port:username:password
#
# Output (Playwright shape expected by Camoufox) -
# {"server": "http://host:port", "username": "...", "password": "..."}


# Checks if the line starts with http://, https:// or sock5://
# If yes we parse with urlparse, if no we try colon split formats
_SCHEME_RE = re.compile(r"^(?P<scheme>https?|socks5)://", re.IGNORECASE)

def _normalize_proxy(line: str) -> Dict[str, str]:
    raw = line.strip()
    if not raw or raw.startswith("#"):
        raise RuntimeError("empty or comment line")

    # In this branch we format url format proxies
    if _SCHEME_RE.search(raw):
        parsed = urlparse(raw)
        scheme = parsed.scheme.lower()
        host = parsed.hostname
        port = parsed.port
        if not (host and port):
            raise RuntimeError(f"Invalid proxy URL: {raw}")
        server = f"{scheme}://{host}:{port}"
        username = parsed.username or ""
        password = parsed.password or ""
        return {"server": server, "username": username, "password": password}

    # In this branch we format colon format proxies
    parts = raw.split(":")
    if len(parts) == 2:
        host, port = parts
        server = f"http://{host}:{port}"
        return {"server": server, "username": "", "password": ""}

    if len(parts) == 4:
        host, port, username, password = parts
        server = f"http://{host}:{port}"
        return {"server": server, "username": username, "password": password}

    raise RuntimeError(f"Unrecognized proxy format: {raw}")

# We pass in a path and load proxies
def load_proxies(path: str) -> List[Dict[str, str]]:
    p = pathlib.Path(path)
    if not p.exists():
        raise RuntimeError(f"Proxy file not found: {path}")
    proxies: List[Dict[str, str]] = []

    with p.open("r", encoding="utf-8") as f:
        for i, line in enumerate(f, start=1):
            line = line.strip()
            if not line or line.startswith("#"):
                continue
            try:
                proxies.append(_normalize_proxy(line))
            except Exception as e:
                raise RuntimeError(f"Invalid proxy on line {i}: {e}") from e
    if not proxies:
        raise RuntimeError("No proxies found in file.")

    return proxies
