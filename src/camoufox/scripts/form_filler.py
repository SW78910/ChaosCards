from typing import Dict
from playwright.sync_api import Page

def fill_form(page: Page, email_record: Dict[str, str]) -> None:
    """
    SITE-SPECIFIC: implement your DOM logic here (sync version).
    Example sketch (replace with real selectors/steps):

        page.fill("#email", email_record["email"])
        page.fill("#password", email_record["password"])
        page.click("button[type=submit]")
        page.wait_for_load_state("networkidle")
    """
    # TODO: your selectors & flow
    return
