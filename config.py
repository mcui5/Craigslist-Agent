from dataclasses import dataclass
from typing import Optional


@dataclass
class Criteria:
    tier: int
    min_beds: int
    max_beds: int
    min_baths: Optional[float]
    max_baths: Optional[float]
    min_price: int
    max_price: int
    washer_dryer_required: bool
    parking_preferred: bool


CRITERIA = {
    1: Criteria(
        tier=1, min_beds=1, max_beds=1,
        min_baths=None, max_baths=None,
        min_price=2500, max_price=4000,
        washer_dryer_required=True,
        parking_preferred=False,
    ),
    2: Criteria(
        tier=2, min_beds=2, max_beds=2,
        min_baths=2, max_baths=2,
        min_price=4000, max_price=6000,
        washer_dryer_required=False,
        parking_preferred=True,
    ),
    3: Criteria(
        tier=3, min_beds=3, max_beds=3,
        min_baths=2, max_baths=2,
        min_price=5000, max_price=9000,
        washer_dryer_required=True,
        parking_preferred=False,
    ),
}

# Craigslist's own SF neighborhood groupings (from its search filter UI). Used as a
# whitelist to reject listings outside San Francisco proper (both sites occasionally
# leak in nearby-city results like Daly City or San Jose despite SF-scoped searches/URLs).
SF_NEIGHBORHOODS = [
    "soma / south beach", "usf / panhandle", "bernal heights", "castro / upper market",
    "cole valley / ashbury hts", "downtown / civic / van ness", "excelsior / outer mission",
    "financial district", "glen park", "lower haight", "haight ashbury", "hayes valley",
    "ingleside / sfsu / ccsf", "inner richmond", "inner sunset / ucsf", "laurel hts / presidio",
    "marina / cow hollow", "mission district", "nob hill", "lower nob hill", "noe valley",
    "north beach / telegraph hill", "pacific heights", "lower pac hts", "potrero hill",
    "richmond / seacliff", "russian hill", "sunset / parkside", "twin peaks / diamond hts",
    "western addition", "bayview", "west portal / forest hill", "visitacion valley",
    "alamo square / nopa", "tenderloin", "treasure island", "portola district",
]

# User's preferred neighborhoods -> keywords matched against listing title/location text.
# This only flags/prioritizes matches; it never excludes listings outside these areas,
# since the brief was "prefer these, but open to other areas".
PREFERRED_NEIGHBORHOOD_KEYWORDS = [
    "soma", "south beach", "rincon hill", "haight", "hayes valley", "mission", "dogpatch", "potrero",
]

MAX_APARTMENTS_COM_DETAIL_VISITS_PER_TIER = 25
