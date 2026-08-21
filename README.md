# SF Apartment Agent

Scrapes Craigslist and Apartments.com for San Francisco apartments matching your
criteria, and texts you when a new one shows up. Zillow is intentionally skipped —
see "Why no Zillow" below.

## Your criteria (config.py)

| Tier | Beds | Baths | Rent range | Washer/dryer | Parking |
|------|------|-------|------------|---------------|---------|
| 1BR  | 1    | any   | $2,500 - $4,000 | required (in-unit) | — |
| 2BR  | 2    | 2     | $4,000 - $6,000 | optional      | preferred |
| 3BR  | 3    | 2     | $5,000 - $9,000 | required (in-unit) | — |

The lower bounds exist as a scam filter — implausibly cheap listings for SF are a
common bait pattern.

Preferred neighborhoods (flagged with a ★, not used to exclude listings): SOMA,
Rincon Hill, Haight, Hayes Valley, Mission, Dogpatch.

Edit [config.py](config.py) if any of this changes.

## Setup

```bash
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
playwright install chromium
```

Copy `.env.example` to `.env` and fill in:
- `GMAIL_ADDRESS` — the Gmail account that sends the notification email
- `GMAIL_APP_PASSWORD` — a Gmail **App Password** (Google Account → Security →
  2-Step Verification → App Passwords). Not your real Gmail password.
- `NOTIFY_PHONE_NUMBER` — your 10-digit number
- `NOTIFY_CARRIER` — `cricket` by default; see `notifier.py` for other supported carriers

## Run it

```bash
python main.py
```

First run creates `data/seen_listings.db` and texts you every current match (could
be a burst of texts). After that, only genuinely new listings trigger a text.

## Scheduling it (Windows Task Scheduler)

1. Open Task Scheduler → Create Basic Task
2. Trigger: e.g. every 30 minutes
3. Action: Start a program
   - Program: `C:\Users\siimp\Desktop\Projects\Zillow Agent\.venv\Scripts\python.exe`
   - Arguments: `main.py`
   - Start in: `C:\Users\siimp\Desktop\Projects\Zillow Agent`

## Important caveats

**Both sites block plain HTTP scraping (verified — a bare `curl` request gets a
403).** This project uses Playwright to drive real Chromium instead.

- **Craigslist**: works fine even in headless mode. Tested and confirmed.
- **Apartments.com**: its Akamai bot protection returns a hard 403 to *headless*
  Chromium specifically (confirmed in testing — this held even after standard
  anti-detection tweaks like hiding `navigator.webdriver`). A normal, visible
  ("headed") browser window gets through fine. Because of this, **the app defaults
  to headed mode** (`HEADLESS=false`), which means:
  - It needs to run in a real Windows desktop session — a Chrome window will
    actually pop up and drive itself while it runs. It can't run in the
    background over SSH or a headless server.
  - In Task Scheduler, use "Run only when user is logged on" (not "whether user
    is logged on or not") so it has a real desktop to render into.
  - If you don't want the window popping up periodically, you can set
    `HEADLESS=true` in `.env`, but expect Apartments.com results to come back
    empty every run — Craigslist will still work normally.
  - Bot protection on either site can still tighten further at any time; if
    Craigslist ever starts returning zero results too, that's the likely cause.

**Apartments.com search results don't show bathroom count** — that only appears on
each property's detail page's floorplan list. For the 2BR and 3BR tiers (which
require exactly 2 baths), the scraper visits each candidate property's detail page
to check real floorplans and their actual per-unit price, capped at 25 properties
per tier per run (`MAX_APARTMENTS_COM_DETAIL_VISITS_PER_TIER` in `config.py`) to
keep runtime reasonable. This means a run can take a few minutes, and if there are
more than 25 candidate properties in a tier, some may not get checked in a given run.

**Parking (2BR) is a soft signal only** — both scrapers infer it from listing text/
amenity tags, not a verified per-unit attribute. Treat it as "mentions parking",
not a guarantee.

**Craigslist's own geographic filter is leaky** — searches scoped to San Francisco
occasionally include nearby cities (Daly City, San Jose, South San Francisco showed
up in testing). Both scrapers filter listings by checking the location text against
San Francisco neighborhood names as a safety net, but a mislabeled listing could
still slip through rarely.

## Why no Zillow

Zillow has a well-documented history of legal action against scrapers and heavy
anti-bot protection. Craigslist + Apartments.com cover your search well enough to
start; Zillow can be added later if you decide the legal/reliability tradeoff is
worth it.
