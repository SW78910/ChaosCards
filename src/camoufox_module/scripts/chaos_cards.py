from typing import Dict
import re
import time
from urllib.parse import urlparse
from playwright.sync_api import Page, TimeoutError as PWTimeoutError


def _wait_for_cloudflare(page: Page, timeout_ms: int) -> None:
    """
    Wait until a Cloudflare 'cf_clearance' cookie exists in this browser context.
    Raises RuntimeError if not found within timeout_ms.
    """
    deadline = time.monotonic() + (timeout_ms / 1000.0)
    while time.monotonic() < deadline:
        try:
            cookies = page.context.cookies()
            for c in cookies:
                if c.get("name") == "cf_clearance":
                    page.wait_for_timeout(2_000)
                    return
        except Exception:
            # If cookie retrieval hiccups, just keep polling
            pass
        page.wait_for_timeout(500)  # 0.5s poll interval

    raise RuntimeError("Cloudflare clearance cookie not found within timeout.")


def submit_chaos_form(page: Page, email_record: Dict[str, str]) -> None:
    """
    Generic handler for the OOS "Notify me" widget seen on multiple product pages.

    Strategy:
      - Find the .oos_notification container (there may be more than one).
      - Inside each, locate the email input with robust fallbacks.
      - Type the email and click the submit anchor (class 'submit_button' / href '#oos-form-submit').
      - Wait briefly for network/DOM changes.
    """
    email = email_record.get("email")
    if not email:
        raise RuntimeError("email_record must contain an 'email' key")

    # We need to check to see if we've passed cf before moving onto the form
    _wait_for_cloudflare(page, timeout_ms=15_000)

    # Move onto the form
    containers = page.locator("div.oos_notification")
    count = containers.count()
    if count == 0:
        raise RuntimeError("No .oos_notification blocks found on the page.")

    # Try each container until one succeeds (helps if multiple blocks exist)
    for i in range(count):
        container = containers.nth(i)

        # --- Find the email input (several robust options) ---
        email_loc = None
        candidate_selectors = [
            # Most specific/semantic first:
            "input[type='email'][name='email']",
            # By placeholder (often stable across variants):
            "input[placeholder='Enter your email address']",
            # By type only inside the widget:
            "input[type='email']",
            # By class seen in your markup:
            "input.field_email",
        ]
        for sel in candidate_selectors:
            loc = container.locator(sel)
            try:
                if loc.count() > 0:
                    loc.first.wait_for(state="visible", timeout=2000)
                    email_loc = loc.first
                    break
            except PWTimeoutError:
                pass

        if email_loc is None:
            # Try the next container
            continue

        # --- Fill the email (clear first in case there's a preset value) ---
        email_loc.fill("")  # defensive clear
        email_loc.fill(email, timeout=5000)

        # --- Find the submit control (it's an <a>, not a <button>) ---
        submit_loc = None
        submit_candidates = [
            # Patterned ID (numeric part changes, prefix/suffix stable)
            "a[id^='oos_notification_'][id$='_submit']",
            # Class from your markup:
            "a.submit_button",
            # Fallback: the anchor used by this widget
            "a[href='#oos-form-submit']",
            # Last resort: visible link with text like "Notify me"
            # (use Playwright text engine; case-insensitive via regex)
            "a:has-text('Notify me')",
        ]
        for sel in submit_candidates:
            loc = container.locator(sel)
            try:
                if loc.count() > 0:
                    loc.first.wait_for(state="visible", timeout=2000)
                    submit_loc = loc.first
                    break
            except PWTimeoutError:
                pass

        if submit_loc is None:
            # Try the next container if submit wasn't found here
            continue

        # Scroll into view (helps when the widget is off-screen)
        try:
            submit_loc.scroll_into_view_if_needed(timeout=2000)
        except PWTimeoutError:
            pass

        # Click submit
        submit_loc.click(timeout=5000)

        # Generic wait: the widget posts via AJAX; give it a moment
        # You can replace this with a specific success selector if you have one.
        try:
            page.wait_for_load_state("networkidle", timeout=5000)
        except PWTimeoutError:
            # Not all sites go idle cleanly; a small fixed pause is fine as a fallback
            page.wait_for_timeout(750)

        # If we reached here, we consider this container handled
        return

    # If we looped through all containers without returning, nothing worked
    raise RuntimeError("Could not locate and submit the notify form on this page.")
