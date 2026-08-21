import logging
import os
from pathlib import Path

from dotenv import load_dotenv
from playwright.sync_api import sync_playwright

import storage
from config import CRITERIA
from notifier import notify_new_listings
from scrapers import apartments_com, craigslist

ENV_PATH = Path(__file__).parent / ".env"

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
log = logging.getLogger("zillow-agent")

USER_AGENT = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36"
)


def run(headless: bool) -> None:
    all_new = []

    with sync_playwright() as pw:
        browser = pw.chromium.launch(headless=headless)
        context = browser.new_context(user_agent=USER_AGENT, viewport={"width": 1280, "height": 900})
        page = context.new_page()

        for tier in CRITERIA:
            log.info("Craigslist: searching %sBR tier", tier)
            try:
                cl_listings = craigslist.fetch_listings(tier, page)
                log.info("Craigslist: %d %sBR results", len(cl_listings), tier)
            except Exception:
                log.exception("Craigslist scrape failed for %sBR tier", tier)
                cl_listings = []

            log.info("Apartments.com: searching %sBR tier", tier)
            try:
                ac_listings = apartments_com.fetch_listings(tier, page)
                log.info("Apartments.com: %d %sBR results", len(ac_listings), tier)
            except Exception:
                log.exception("Apartments.com scrape failed for %sBR tier", tier)
                ac_listings = []

            tier_listings = cl_listings + ac_listings
            new_listings = storage.filter_new(tier_listings)
            log.info("%sBR tier: %d new matches", tier, len(new_listings))

            storage.mark_seen(tier_listings)
            all_new.extend(new_listings)

        browser.close()

    if all_new:
        log.info("Texting %d new match(es)", len(all_new))
        notify_new_listings(all_new)
    else:
        log.info("No new matches this run")


if __name__ == "__main__":
    load_dotenv(dotenv_path=ENV_PATH)

    # Default to headed: Apartments.com's Akamai bot protection returns a hard 403 to
    # headless Chromium (confirmed in testing, even with standard anti-detection tweaks),
    # while a normal visible browser gets through. Craigslist works fine either way.
    headless_env = os.environ.get("HEADLESS", "false").strip().lower()
    run(headless=headless_env in ("true", "1", "yes"))
