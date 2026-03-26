from __future__ import annotations

import hashlib
import random
from dataclasses import dataclass, asdict
from datetime import datetime, timedelta, timezone
from typing import Any

logger_name = "ticket_pipeline.scraper"


@dataclass(frozen=True)
class RawListing:
    event_name: str
    date: str
    location: str
    price: str
    available_tickets: Any
    source_url: str

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


class TicketScraper:
    """
    Simulates a real-world scraper by producing semi-messy, inconsistent raw data.
    Downstream components (parser + DB) should handle normalization and validation.
    """

    def __init__(self, seed: int = 42) -> None:
        self._rng = random.Random(seed)

    def scrape(self, limit: int = 40) -> list[dict[str, Any]]:
        events = [
            ("Taylor Swift | The Eras Tour", "Stadium"),
            ("NBA: Lakers vs Warriors", "Arena"),
            ("Coldplay: Music of the Spheres", "Stadium"),
            ("Hamilton (Touring)", "Theater"),
            ("UFC Fight Night", "Arena"),
            ("MLB: Yankees vs Red Sox", "Ballpark"),
            ("EDC Las Vegas", "Festival Grounds"),
            ("Adele Live", "Arena"),
        ]

        cities = [
            ("New York", "NY", "USA"),
            ("Los Angeles", "CA", "USA"),
            ("Chicago", "IL", "USA"),
            ("Austin", "TX", "USA"),
            ("Miami", "FL", "USA"),
            ("Seattle", "WA", "USA"),
            ("Boston", "MA", "USA"),
            ("Las Vegas", "NV", "USA"),
        ]

        raw: list[RawListing] = []
        now = datetime.now(timezone.utc)

        for _ in range(limit):
            (event, venue_type) = self._rng.choice(events)
            (city, state, country) = self._rng.choice(cities)

            # Messy location formats on purpose (parser standardizes)
            location_variants = [
                f"{city}, {state}",
                f"{city} - {state}",
                f"{city} / {state} / {country}",
                f"{city} {state}",
                f"{city}, {state}, {country}",
            ]
            location = self._rng.choice(location_variants)

            # Messy price formats on purpose (parser converts to float)
            base_price = self._rng.uniform(45, 750)
            price_variants = [
                f"${base_price:,.2f}",
                f"USD {base_price:,.2f}",
                f"{base_price:,.0f} usd",
                f"{base_price:,.2f}",
                f"${base_price:,.0f}",
            ]
            price = self._rng.choice(price_variants)

            # Some sources provide availability as int/string/"low"/None
            availability_variants: list[Any] = [
                self._rng.randint(1, 12),
                str(self._rng.randint(1, 12)),
                self._rng.choice(["low", "limited", "many"]),
                None,
            ]
            available_tickets = self._rng.choice(availability_variants)

            # Date string variants (parser normalizes to ISO 8601)
            dt = now + timedelta(days=self._rng.randint(1, 180), hours=self._rng.randint(0, 23))
            date_variants = [
                dt.strftime("%Y-%m-%d"),
                dt.strftime("%m/%d/%Y"),
                dt.strftime("%Y-%m-%dT%H:%M:%SZ"),
                dt.strftime("%b %d, %Y"),
            ]
            date = self._rng.choice(date_variants)

            source_url = self._make_source_url(event, city, venue_type, dt)

            raw.append(
                RawListing(
                    event_name=event,
                    date=date,
                    location=location,
                    price=price,
                    available_tickets=available_tickets,
                    source_url=source_url,
                )
            )

        return [r.to_dict() for r in raw]

    def _make_source_url(self, event: str, city: str, venue_type: str, dt: datetime) -> str:
        slug = f"{event}-{city}-{venue_type}-{dt.date().isoformat()}".lower()
        slug = "".join(ch if ch.isalnum() else "-" for ch in slug)
        slug = "-".join(filter(None, slug.split("-")))

        h = hashlib.sha1(f"{slug}".encode("utf-8")).hexdigest()[:10]
        return f"https://example-ticket-source.test/listings/{slug}?ref={h}"
