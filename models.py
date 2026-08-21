from dataclasses import dataclass
from typing import Optional


@dataclass
class Listing:
    source: str            # "craigslist" or "apartments_com"
    external_id: str       # unique id from the source, used for dedupe
    tier: int              # 1, 2, or 3 bedroom tier
    title: str
    price: Optional[int]
    beds: Optional[int]
    baths: Optional[float]
    location: str
    url: str
    washer_dryer: Optional[bool] = None   # None = unknown/unverified
    parking: Optional[bool] = None        # None = unknown/unverified
    preferred_neighborhood: bool = False

    @property
    def dedupe_key(self) -> str:
        return f"{self.source}:{self.external_id}"
