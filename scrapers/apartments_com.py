import re

from config import (
    CRITERIA,
    MAX_APARTMENTS_COM_DETAIL_VISITS_PER_TIER,
    PREFERRED_NEIGHBORHOOD_KEYWORDS,
)
from models import Listing


def _build_search_url(tier: int) -> str:
    c = CRITERIA[tier]
    return f"https://www.apartments.com/san-francisco-ca/{c.min_beds}-bedrooms-{c.min_price}-to-{c.max_price}/"


def _is_preferred(text: str) -> bool:
    text = text.lower()
    return any(k in text for k in PREFERRED_NEIGHBORHOOD_KEYWORDS)


def _parse_price(text: str):
    digits = re.sub(r"[^\d]", "", text or "")
    return int(digits) if digits else None


def _search_candidates(tier: int, page) -> list:
    """Property-level cards: cheap to gather, but no per-unit bathroom count."""
    c = CRITERIA[tier]
    page.goto(_build_search_url(tier), wait_until="domcontentloaded", timeout=30000)
    try:
        page.wait_for_selector("article.placard", timeout=20000)
    except Exception:
        return []

    candidates = []
    for card in page.query_selector_all("article.placard"):
        listing_id = card.get_attribute("data-listingid")
        detail_url = card.get_attribute("data-url")
        if not listing_id or not detail_url:
            continue

        title_el = card.query_selector(".property-title, .js-placardTitle")
        address_el = card.query_selector(".property-address")
        price_el = card.query_selector(".priceTextBox")
        amenities_el = card.query_selector(".property-amenities")

        title = title_el.inner_text().strip() if title_el else "Apartments.com listing"
        address = address_el.inner_text().strip() if address_el else ""
        amenities_text = amenities_el.inner_text().strip().lower() if amenities_el else ""

        if "san francisco" not in address.lower():
            continue

        starting_price = _parse_price(price_el.inner_text() if price_el else "")
        # Starting price is the cheapest unit in the property; skip only if even that
        # exceeds budget. The real per-unit price gets checked on the detail page for
        # tiers with a bath requirement -- for tiers without one, starting_price is the
        # only price signal available, so it also gets held to the min_price floor below.
        if starting_price is not None and starting_price > c.max_price:
            continue

        has_washer_dryer = "washer" in amenities_text and "dryer" in amenities_text
        if c.washer_dryer_required and not has_washer_dryer:
            continue

        has_parking = "garage" in amenities_text or "parking" in amenities_text

        candidates.append({
            "listing_id": listing_id,
            "detail_url": detail_url,
            "title": title,
            "address": address,
            "washer_dryer": has_washer_dryer,
            "parking": has_parking,
            "starting_price": starting_price,
        })

    return candidates


def _matching_floorplans(tier: int, detail_url: str, page) -> list:
    """Visit a property's page and return floorplans matching exact beds/baths/price."""
    c = CRITERIA[tier]
    page.goto(detail_url, wait_until="domcontentloaded", timeout=30000)
    try:
        page.wait_for_selector(".priceBedRangeInfo", timeout=10000)
    except Exception:
        return []

    matches = []
    for row in page.query_selector_all(".priceBedRangeInfo"):
        tour_btn = row.query_selector("button.js-tourFloorplan")
        if not tour_btn:
            continue
        beds_attr = tour_btn.get_attribute("data-beds")
        baths_attr = tour_btn.get_attribute("data-baths")
        rentalkey = tour_btn.get_attribute("data-modelkey") or tour_btn.get_attribute("data-rentalkey")
        if beds_attr is None or baths_attr is None:
            continue

        beds = int(float(beds_attr))
        baths = float(baths_attr)
        if beds != c.min_beds:
            continue
        if c.min_baths is not None and baths != c.min_baths:
            continue

        rent_el = row.query_selector(".rentLabel")
        price = _parse_price(rent_el.inner_text() if rent_el else "")
        if price is not None and not (c.min_price <= price <= c.max_price):
            continue

        matches.append({"rentalkey": rentalkey, "beds": beds, "baths": baths, "price": price})

    return matches


def fetch_listings(tier: int, page) -> list:
    c = CRITERIA[tier]
    candidates = _search_candidates(tier, page)

    # Bathroom count only exists on the detail page, so it must be verified per
    # property when the tier requires an exact bath count (2BR, 3BR). This is the
    # expensive part of the scrape, so it's capped.
    candidates = candidates[:MAX_APARTMENTS_COM_DETAIL_VISITS_PER_TIER]

    listings = []
    for candidate in candidates:
        if c.min_baths is None:
            # No bath requirement for this tier (1BR) -- no need to open the detail page.
            # starting_price (the property's cheapest unit) is the only price signal
            # available here, so it's what gets held to the min_price scam floor.
            price = candidate["starting_price"]
            if price is not None and not (c.min_price <= price <= c.max_price):
                continue
            listings.append(Listing(
                source="apartments_com",
                external_id=candidate["listing_id"],
                tier=tier,
                title=candidate["title"],
                price=price,
                beds=c.min_beds,
                baths=None,
                location=candidate["address"] or "San Francisco",
                url=candidate["detail_url"],
                washer_dryer=candidate["washer_dryer"] or None,
                parking=candidate["parking"] or None,
                preferred_neighborhood=_is_preferred(f"{candidate['title']} {candidate['address']}"),
            ))
            continue

        matches = _matching_floorplans(tier, candidate["detail_url"], page)
        for match in matches:
            external_id = match["rentalkey"] or f"{candidate['listing_id']}:{match['beds']}-{match['baths']}"
            listings.append(Listing(
                source="apartments_com",
                external_id=external_id,
                tier=tier,
                title=candidate["title"],
                price=match["price"],
                beds=match["beds"],
                baths=match["baths"],
                location=candidate["address"] or "San Francisco",
                url=candidate["detail_url"],
                washer_dryer=candidate["washer_dryer"] or None,
                parking=candidate["parking"] or None,
                preferred_neighborhood=_is_preferred(f"{candidate['title']} {candidate['address']}"),
            ))

    return listings
