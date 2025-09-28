from typing import Dict, Optional, List, TYPE_CHECKING
import time
from playwright.async_api import Page, TimeoutError as PWTimeoutError, Locator  # type: ignore


# --- Tunable timeouts (modest bumps) ---
CF_TIMEOUT_MS = 20_000
CF_POLL_MS = 600
VISIBLE_TIMEOUT_MS = 3_000
FILL_TIMEOUT_MS = 7_000
CLICK_TIMEOUT_MS = 7_000
NETWORK_IDLE_TIMEOUT_MS = 7_000
NETWORK_IDLE_FALLBACK_MS = 1_000
POST_SUBMIT_PAUSE_MS_DEFAULT = 2_000  # visual pause to see feedback
COOKIE_BANNER_WAIT_MS = 3_000
COOKIE_BANNER_HIDE_WAIT_MS = 2_000


async def _wait_for_cloudflare(page: Page, timeout_ms: int = CF_TIMEOUT_MS) -> None:
    """Wait until a Cloudflare 'cf_clearance' cookie exists in this browser context."""
    deadline = time.monotonic() + (timeout_ms / 1000.0)
    while time.monotonic() < deadline:
        try:
            cookies = await page.context.cookies()
            if any(c.get("name") == "cf_clearance" for c in cookies):
                await page.wait_for_timeout(2_000)  # allow interstitials to clear
                return
        except Exception:
            pass
        await page.wait_for_timeout(CF_POLL_MS)
    raise RuntimeError("Cloudflare clearance cookie not found within timeout.")


async def _accept_cookies_if_present(page: Page) -> None:
    """
    Accept the site's cookie banner without using classes:
    - Prefer exact text match 'Accept all'
    - Fallback to XPath on common clickable tags with the same text
    """
    accept_text = "Accept all"

    # Try text locator first
    try:
        loc = page.get_by_text(accept_text, exact=True)
        if await loc.count() > 0:
            await loc.first.wait_for(state="visible", timeout=COOKIE_BANNER_WAIT_MS)
            await loc.first.click(timeout=CLICK_TIMEOUT_MS)
            # Wait briefly for the banner to go away
            try:
                await page.get_by_text(accept_text, exact=True).first.wait_for(
                    state="hidden", timeout=COOKIE_BANNER_HIDE_WAIT_MS
                )
            except PWTimeoutError:
                pass
            return
    except PWTimeoutError:
        pass

    # Fallback: XPath (button/span/a with exact normalized text)
    try:
        xpath = "xpath=//*[self::button or self::span or self::a][normalize-space()='Accept all']"
        loc = page.locator(xpath)
        if await loc.count() > 0:
            await loc.first.wait_for(state="visible", timeout=COOKIE_BANNER_WAIT_MS)
            await loc.first.click(timeout=CLICK_TIMEOUT_MS)
            try:
                await page.locator(xpath).first.wait_for(state="hidden", timeout=COOKIE_BANNER_HIDE_WAIT_MS)
            except PWTimeoutError:
                pass
    except PWTimeoutError:
        pass


async def _first_visible(container: Locator, selectors: List[str], timeout_ms: int) -> Optional[Locator]:
    """Return the first locator in 'selectors' that exists and becomes visible; else None."""
    for sel in selectors:
        loc = container.locator(sel)
        try:
            if await loc.count() > 0:
                await loc.first.wait_for(state="visible", timeout=timeout_ms)
                return loc.first
        except PWTimeoutError:
            continue
    return None


async def _soft_settle(page: Page) -> None:
    """Prefer network idle; else brief fixed pause."""
    try:
        await page.wait_for_load_state("networkidle", timeout=NETWORK_IDLE_TIMEOUT_MS)
    except PWTimeoutError:
        await page.wait_for_timeout(NETWORK_IDLE_FALLBACK_MS)


async def submit_chaos_form_async(
    page: Page,
    email_record: Dict[str, str],
    post_submit_pause_ms: int = POST_SUBMIT_PAUSE_MS_DEFAULT,  # visual delay after submit
) -> None:
    """
    Submit the OOS "Notify me" widget.

    Notes:
      - DOM selection for the form is EXACTLY the same as your original.
      - Slightly increased timeouts for laggy connections.
      - One clean retry for a flaky submit click.
      - Cookie accept uses text/XPath only (no classes).
      - Optional visual pause after submit to see feedback.
    """
    email = (email_record.get("email") or "").strip()
    if not email:
        raise RuntimeError("email_record must contain an 'email' key")

    # Cloudflare first, then try to accept cookies by text
    await _wait_for_cloudflare(page, timeout_ms=CF_TIMEOUT_MS)
    await _accept_cookies_if_present(page)

    # --- Original selection logic (unchanged) ---
    containers = page.locator("div.oos_notification")
    count = await containers.count()
    if count == 0:
        raise RuntimeError("No .oos_notification blocks found on the page.")

    candidate_selectors = [
        "input[type='email'][name='email']",
        "input[placeholder='Enter your email address']",
        "input[type='email']",
        "input.field_email",
    ]
    submit_candidates = [
        "a[id^='oos_notification_'][id$='_submit']",
        "a.submit_button",
        "a[href='#oos-form-submit']",
        "a:has-text('Notify me')",
    ]

    for i in range(count):
        container = containers.nth(i)

        email_loc = await _first_visible(container, candidate_selectors, VISIBLE_TIMEOUT_MS)
        if email_loc is None:
            continue

        await email_loc.fill("", timeout=FILL_TIMEOUT_MS)
        await email_loc.fill(email, timeout=FILL_TIMEOUT_MS)

        submit_loc = await _first_visible(container, submit_candidates, VISIBLE_TIMEOUT_MS)
        if submit_loc is None:
            continue

        try:
            await submit_loc.scroll_into_view_if_needed(timeout=VISIBLE_TIMEOUT_MS)
        except PWTimeoutError:
            pass

        # Click submit with a single retry if it times out
        try:
            await submit_loc.click(timeout=CLICK_TIMEOUT_MS)
        except PWTimeoutError:
            submit_loc_retry = await _first_visible(container, submit_candidates, VISIBLE_TIMEOUT_MS)
            if submit_loc_retry is None:
                continue
            try:
                await submit_loc_retry.click(timeout=CLICK_TIMEOUT_MS)
            except PWTimeoutError:
                continue  # try next container

        await _soft_settle(page)
        if post_submit_pause_ms > 0:
            await page.wait_for_timeout(post_submit_pause_ms)

        return  # success

    raise RuntimeError("Could not locate and submit the notify form on this page.")
