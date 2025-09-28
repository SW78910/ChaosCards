import asyncio
import time
from typing import Dict, Any
from camoufox.async_api import AsyncCamoufox
from playwright.async_api import Page as AsyncPage, TimeoutError as PWTimeoutError  # type: ignore
from logging_config import get_logger

log = get_logger("camoform.browser")


async def _new_page_async(browser: AsyncCamoufox, url: str, timeout_ms: int) -> AsyncPage:
    """Create a page and navigate to URL (async)."""
    page = await browser.new_page()
    # In Playwright's async API this setter is synchronous (no await needed).
    page.set_default_navigation_timeout(timeout_ms)
    await page.goto(url, timeout=timeout_ms)
    await page.wait_for_load_state("domcontentloaded")
    return page


async def _run_one_job_async(
    *,
    url: str,
    email_record: Dict[str, str],
    proxy: Dict[str, str],
    settings: Dict[str, Any],
) -> dict:
    """
    Async core: launch one Camoufox instance with the given proxy, open the URL,
    run the site's form logic, and exit. Returns a small result dict.
    """
    headless = settings["headless"]
    humanize = settings["humanize"]
    disable_coop = settings["disable_coop"]
    block_images = settings["block_images"]
    timeout_ms = settings["navigation_timeout_ms"]

    # Import here so we don't try to pickle callables across processes.
    from camoufox_module.scripts.chaos_cards import submit_chaos_form_async

    try:
        # Camoufox async usage mirrors Playwright async — see docs.  (geoip stays ON)
        # https://camoufox.com/python/usage/
        async with AsyncCamoufox(
            geoip=True,
            proxy=proxy,  # {"server","username","password"}
            headless=headless,
            humanize=humanize,
            disable_coop=disable_coop,
            block_images=block_images,
        ) as browser:
            log.info("Launched browser with proxy=%s", proxy.get("server"))
            page = await _new_page_async(browser, url, timeout_ms)
            await submit_chaos_form_async(page, email_record)
            await asyncio.sleep(0.3)  # small delay; optional
            return {
                "ok": True,
                "email": email_record.get("email", ""),
                "proxy": proxy.get("server", ""),
            }

    except Exception as e:
        return {
            "ok": False,
            "email": email_record.get("email", ""),
            "proxy": proxy.get("server", ""),
            "error": str(e),
        }


def run_one_job_sync(
    *,
    url: str,
    email_record: Dict[str, str],
    proxy: Dict[str, str],
    settings: Dict[str, Any],
) -> dict:
    """
    Public sync wrapper used by the ProcessPool workers.
    It creates/closes its own event loop via asyncio.run().
    """
    try:
        return asyncio.run(
            _run_one_job_async(
                url=url,
                email_record=email_record,
                proxy=proxy,
                settings=settings,
            )
        )
    except Exception as e:
        return {
            "ok": False,
            "email": email_record.get("email", ""),
            "proxy": proxy.get("server", ""),
            "error": str(e),
        }
