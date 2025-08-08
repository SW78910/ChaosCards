from __future__ import annotations
import time
from typing import Dict, Any
from camoufox.sync_api import Camoufox
from playwright.sync_api import Page
from src.logging_config import get_logger

log = get_logger("camoform.browser")

def _new_page(browser: Camoufox, url: str, timeout_ms: int) -> Page:
    """Create a page and navigate to URL (sync)."""
    page = browser.new_page()
    page.goto(url, timeout=timeout_ms)
    page.wait_for_load_state("domcontentloaded")
    return page

def run_one_job_sync(
    *,
    url: str,
    email_record: Dict[str, str],
    proxy: Dict[str, str],
    settings: Dict[str, Any],
) -> dict:
    """
    Launch one Camoufox instance with the given proxy, open the URL,
    run the site's form logic, and exit. Returns a small result dict.
    """
    # Pull launch/navigation options
    headless = settings.get("headless", True)
    humanize = settings.get("humanize", True)
    disable_coop = settings.get("disable_coop", False)
    block_images = settings.get("block_images", False)
    timeout_ms = settings.get("navigation_timeout_ms", 60_000)

    # Import here so we don't try to pickle callables across processes.
    from .form_filler import fill_form

    try:
        # Camoufox sync usage mirrors Playwright sync—just change the init call. :contentReference[oaicite:1]{index=1}
        with Camoufox(
            geoip=True,            # pairs well with proxies; optional. :contentReference[oaicite:2]{index=2}
            proxy=proxy,           # {"server","username","password"}
            headless=headless,
            humanize=humanize,
            disable_coop=disable_coop,
            block_images=block_images,
        ) as browser:
            log.info("Launched browser with proxy=%s", proxy.get("server"))
            page = _new_page(browser, url, timeout_ms)
            fill_form(page, email_record)
            time.sleep(0.3)  # small delay; can be removed
            return {
                "ok": True,
                "email": email_record.get("email", ""),
                "proxy": proxy.get("server", ""),
            }

    except Exception as e:
        log.exception("Job failed for %s on %s",
                      email_record.get("email"), proxy.get("server"))
        return {
            "ok": False,
            "email": email_record.get("email", ""),
            "proxy": proxy.get("server", ""),
            "error": str(e),
        }
