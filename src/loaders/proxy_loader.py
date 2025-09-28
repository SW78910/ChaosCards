from typing import Dict, List
from urllib.parse import urlparse, unquote
import pathlib
import re

"""
Oxylabs proxy loader for Residential + ISP formats.

SUPPORTED INPUT LINES (one per line in proxies.txt)

1) Residential: Country sticky ("normal"):
   - http://customer-USER:PASSWORD@gb-pr.oxylabs.io:20009
   - https://customer-USER:PASSWORD@gb-pr.oxylabs.io:20006
   - customer-USER:PASSWORD@gb-pr.oxylabs.io:20000

   Notes:
   - Host is <cc>-pr.oxylabs.io, where <cc> is a 2-letter country code (e.g., "gb").
   - Username MUST start with "customer-".
   - Country/city/session flags may be appended to the username (e.g., customer-USER-cc-GB-city-london-sessid-abc).
   - Sticky country ports return the same IP while you keep the same port (Oxylabs “sticky entry nodes”).

2) Residential: Backconnect ("backtunnel"):
   - customer-USER_FLAGS:PASSWORD@pr.oxylabs.io:7777
   - http://customer-USER_FLAGS:PASSWORD@pr.oxylabs.io:7777
   - https://customer-USER_FLAGS:PASSWORD@pr.oxylabs.io:7777

   Notes:
   - Host is pr.oxylabs.io and port MUST be 7777.
   - Username MUST start with "customer-".
   - Use flags like -cc-GB, -city-london, -sessid-<alnum>, -sesstime-<minutes>, etc.

3) ISP proxies (static ports):
   - user-USERNAME:PASSWORD@isp.oxylabs.io:8001
   - http://user-USERNAME:PASSWORD@isp.oxylabs.io:8004
   - https://user-USERNAME:PASSWORD@isp.oxylabs.io:8009

   Notes:
   - Host is always isp.oxylabs.io.
   - Username MUST start with "user-".
   - Each port corresponds to one of your assigned ISP IPs; e.g. port 8001 is your first IP.
   - Example from your list: user-demo:PASSWORD@isp.oxylabs.io:8001 (US; e.g., 198.145.50.230)
     Another example: user-demo:PASSWORD@isp.oxylabs.io:8004 (UK; e.g., 103.104.20.14)
   - Change the port (8001, 8002, 8003, …) to switch which assigned IP you use.

PASSWORDS:
- May contain punctuation (e.g., '+'); percent-encoding is allowed.

OUTPUT:
List[Dict[str,str]] with items like:
  {"server": "http://host:port", "username": "...", "password": "..."}

RULES:
- Only HTTP(S) schemes. We coerce HTTPS -> HTTP for Playwright/Camoufox.
- socks5 is NOT supported (will raise).
- Allowed hosts: pr.oxylabs.io (port 7777), <cc>-pr.oxylabs.io (any valid port),
  or isp.oxylabs.io (any valid port).
"""

_SCHEME_RE = re.compile(r"^(?P<scheme>https?|socks5)://", re.IGNORECASE)
_COUNTRY_HOST_RE = re.compile(r"^(?P<cc>[a-z]{2})-pr\.oxylabs\.io$", re.IGNORECASE)


def _parse_line(line: str) -> Dict[str, str]:
    s = line.strip()
    if not s or s.startswith("#"):
        raise RuntimeError("empty or comment line")

    scheme = "http"
    username = ""
    password = ""
    host = ""
    port = 0

    if _SCHEME_RE.match(s):
        # URL form with scheme
        parsed = urlparse(s)
        sch = (parsed.scheme or "").lower()
        if sch == "socks5":
            raise RuntimeError("socks5 is not supported")
        # Playwright/Camoufox: use HTTP proxy string; treat https as http.
        scheme = "http"
        host = (parsed.hostname or "").lower()
        port = parsed.port or 0
        username = unquote(parsed.username or "")
        password = unquote(parsed.password or "")
    else:
        # user:pass@host:port (no scheme)
        if "@" not in s or ":" not in s:
            raise RuntimeError("Unsupported format. See docstring for accepted Oxylabs forms.")
        creds, hostport = s.rsplit("@", 1)         # last '@' in case password ever contains '@'
        if ":" not in hostport:
            raise RuntimeError("Missing :port in host section")
        user, pwd = creds.split(":", 1)            # first ':' splits user from password
        username = unquote(user)
        password = unquote(pwd)
        host, port_s = hostport.rsplit(":", 1)     # last ':' splits host from port
        host = host.lower()
        try:
            port = int(port_s)
        except ValueError:
            raise RuntimeError(f"Invalid port '{port_s}'")

    # Validate Oxylabs hosts + username prefixes
    if host == "pr.oxylabs.io":
        if port != 7777:
            raise RuntimeError(f"Backconnect must use pr.oxylabs.io:7777 (got {host}:{port})")
        if not username.startswith("customer-"):
            raise RuntimeError("Backconnect username must start with 'customer-'.")
    elif _COUNTRY_HOST_RE.match(host):
        if port <= 0 or port > 65535:
            raise RuntimeError(f"Invalid port '{port}'")
        if not username.startswith("customer-"):
            raise RuntimeError("Country entry username must start with 'customer-'.")
    elif host == "isp.oxylabs.io":
        if port <= 0 or port > 65535:
            raise RuntimeError(f"Invalid port '{port}'")
        if not username.startswith("user-"):
            raise RuntimeError("ISP username must start with 'user-'.")
    else:
        raise RuntimeError(
            f"Host must be pr.oxylabs.io, <cc>-pr.oxylabs.io, or isp.oxylabs.io (got {host})"
        )

    return {
        "server": f"http://{host}:{port}",  # always http for Playwright/Camoufox
        "username": username,
        "password": password,
    }


def load_proxies(path: str) -> List[Dict[str, str]]:
    p = pathlib.Path(path)
    if not p.exists():
        raise RuntimeError(f"Proxy file not found: {path}")

    proxies: List[Dict[str, str]] = []
    with p.open("r", encoding="utf-8") as f:
        for i, line in enumerate(f, start=1):
            s = line.strip()
            if not s or s.startswith("#"):
                continue
            try:
                proxies.append(_parse_line(s))
            except Exception as e:
                raise RuntimeError(f"Invalid proxy on line {i}: {e}") from e

    if not proxies:
        raise RuntimeError("No proxies found in file.")
    return proxies
