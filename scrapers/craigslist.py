import re

from config import CRITERIA, PREFERRED_NEIGHBORHOOD_KEYWORDS, SF_NEIGHBORHOODS
from models import Listing

BASE_URL = "https://www.craigslist.org/search/subarea/sfc"
LAUNDRY_WD_IN_UNIT = "1"


def _build_url(tier: int) -> str:
    c = CRITERIA[tier]
    params = {
        "cat": "apa",
        "min_bedrooms": c.min_beds,
        "max_bedrooms": c.max_beds,
        "min_price": c.min_price,
        "max_price": c.max_price,
    }
    if c.min_baths is not None:
        params["min_bathrooms"] = c.min_baths
        params["max_bathrooms"] = c.max_baths
    if c.washer_dryer_required:
        params["laundry"] = LAUNDRY_WD_IN_UNIT
    query = "&".join(f"{k}={v}" for k, v in params.items())
    return f"{BASE_URL}?{query}"


def _is_in_sf(text: str) -> bool:
    text = text.lower()
    if "san francisco" in text or text.strip() == "sf":
        return True
    return any(n in text for n in SF_NEIGHBORHOODS)


def _is_preferred(text: str) -> bool:
    text = text.lower()
    return any(k in text for k in PREFERRED_NEIGHBORHOOD_KEYWORDS)


def fetch_listings(tier: int, page) -> list:
    c = CRITERIA[tier]
    url = _build_url(tier)
    page.goto(url, wait_until="domcontentloaded", timeout=30000)

    try:
        # NOTE: ".no-results" is always present in the DOM (just CSS-hidden when there
        # are results), so it can't be used as a "no results" signal here -- waiting on
        # it alongside "div[data-pid]" would resolve instantly and race the real cards.
        page.wait_for_selector("div[data-pid]", timeout=15000)
    except Exception:
        # No cards rendered in time -- either a genuine zero-result search, a slow
        # render, or a bot-block interstitial. Caller logs the empty result and moves on.
        return []

    cards = page.query_selector_all("div[data-pid]")
    listings = []

    for card in cards:
        pid = card.get_attribute("data-pid")
        title_el = card.query_selector("a.posting-title")
        price_el = card.query_selector("span.priceinfo")
        beds_el = card.query_selector("span.post-bedrooms")
        loc_el = card.query_selector("span.result-location")
        if not pid or not title_el:
            continue

        title = title_el.inner_text().strip()
        listing_url = title_el.get_attribute("href")
        price_text = price_el.inner_text().strip() if price_el else ""
        price = int(re.sub(r"[^\d]", "", price_text)) if price_text else None

        beds_text = beds_el.inner_text().strip() if beds_el else ""
        beds_match = re.search(r"(\d+)br", beds_text)
        beds = int(beds_match.group(1)) if beds_match else None

        location = loc_el.inner_text().strip() if loc_el else ""

        # Craigslist's bedroom filter can be inexact (e.g. "1BR + den" tagged as 2br),
        # so re-check the exact count client-side rather than trusting the query alone.
        if beds is not None and beds != c.min_beds:
            continue
        if not _is_in_sf(f"{location} {title}"):
            continue

        listings.append(Listing(
            source="craigslist",
            external_id=pid,
            tier=tier,
            title=title,
            price=price,
            beds=beds,
            baths=c.min_baths,  # enforced server-side via min/max_bathrooms query params
            location=location or "San Francisco",
            url=listing_url,
            washer_dryer=True if c.washer_dryer_required else None,
            parking=None,  # not shown in search results; treated as unknown
            preferred_neighborhood=_is_preferred(f"{location} {title}"),
        ))

    return listings
