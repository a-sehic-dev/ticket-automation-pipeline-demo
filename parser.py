from __future__ import annotations

import re
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Any, Iterable


@dataclass(frozen=True)
class TicketListing:
    event_name: str
    date: str  # ISO 8601 (UTC) string
    location: str  # Standardized "City, ST, USA" (or best-effort)
    price: float
    available_tickets: int | None
    source_url: str

    def to_dict(self) -> dict[str, Any]:
        return {
            "event_name": self.event_name,
            "date": self.date,
            "location": self.location,
            "price": self.price,
            "available_tickets": self.available_tickets,
            "source_url": self.source_url,
        }


class TicketParser:
    def parse_many(self, raw_listings: Iterable[dict[str, Any]]) -> list[TicketListing]:
        parsed: list[TicketListing] = []
        for item in raw_listings:
            parsed.append(self.parse_one(item))
        return parsed

    def parse_one(self, raw: dict[str, Any]) -> TicketListing:
        event_name = self._clean_text(self._require_str(raw, "event_name"))
        source_url = self._clean_text(self._require_str(raw, "source_url"))

        date_raw = self._clean_text(self._require_str(raw, "date"))
        date_iso = self._normalize_date_to_utc_iso(date_raw)

        location_raw = self._clean_text(self._require_str(raw, "location"))
        location_std = self._standardize_location(location_raw)

        price_raw = raw.get("price")
        price = self._parse_price_to_float(price_raw)

        available = self._parse_available_tickets(raw.get("available_tickets"))

        return TicketListing(
            event_name=event_name,
            date=date_iso,
            location=location_std,
            price=price,
            available_tickets=available,
            source_url=source_url,
        )

    def _require_str(self, obj: dict[str, Any], key: str) -> str:
        val = obj.get(key)
        if not isinstance(val, str) or not val.strip():
            raise ValueError(f"Missing/invalid required field: {key}")
        return val

    def _clean_text(self, s: str) -> str:
        s = s.strip()
        s = re.sub(r"\s+", " ", s)
        return s

    def _parse_price_to_float(self, price: Any) -> float:
        if price is None:
            raise ValueError("Missing required field: price")

        if isinstance(price, (int, float)):
            return float(price)

        if not isinstance(price, str):
            raise ValueError("Invalid price type")

        s = price.strip().lower()
        s = s.replace(",", "")
        s = re.sub(r"^(usd\s+)", "", s)
        s = re.sub(r"(\s+usd)$", "", s)
        s = s.replace("$", "").strip()

        try:
            return float(s)
        except ValueError as e:
            raise ValueError(f"Unparseable price: {price!r}") from e

    def _parse_available_tickets(self, v: Any) -> int | None:
        if v is None:
            return None
        if isinstance(v, int):
            return max(v, 0)
        if isinstance(v, str):
            s = v.strip().lower()
            if s.isdigit():
                return int(s)
            if s in {"low", "limited"}:
                return 2
            if s in {"many"}:
                return 8
        return None

    def _normalize_date_to_utc_iso(self, s: str) -> str:
        s = s.strip()
        candidates = [
            "%Y-%m-%d",
            "%m/%d/%Y",
            "%Y-%m-%dT%H:%M:%SZ",
            "%b %d, %Y",
        ]
        last_err: Exception | None = None
        for fmt in candidates:
            try:
                dt = datetime.strptime(s, fmt)
                if fmt in {"%Y-%m-%dT%H:%M:%SZ"}:
                    dt = dt.replace(tzinfo=timezone.utc)
                else:
                    dt = dt.replace(tzinfo=timezone.utc)
                return dt.astimezone(timezone.utc).isoformat().replace("+00:00", "Z")
            except Exception as e:  # noqa: BLE001 - best-effort multi-format parsing
                last_err = e
        raise ValueError(f"Unparseable date: {s!r}") from last_err

    def _standardize_location(self, s: str) -> str:
        """
        Best-effort normalization into: "City, ST, USA" (if country missing, keep city/state).
        """
        s = re.sub(r"\s*[-/]\s*", ", ", s.strip())
        s = re.sub(r"\s+", " ", s)
        parts = [p.strip() for p in s.split(",") if p.strip()]

        if len(parts) == 1:
            # Try to split "City ST"
            m = re.match(r"^(?P<city>.+?)\s+(?P<state>[A-Za-z]{2})$", parts[0])
            if m:
                city = self._title_case(m.group("city"))
                state = m.group("state").upper()
                return f"{city}, {state}"
            return self._title_case(parts[0])

        city = self._title_case(parts[0])
        state = parts[1].upper() if len(parts) >= 2 else ""
        country = parts[2].upper() if len(parts) >= 3 else ""

        if country in {"US", "USA", "UNITED STATES", "UNITED STATES OF AMERICA"}:
            country = "USA"

        if state and country:
            return f"{city}, {state}, {country}"
        if state:
            return f"{city}, {state}"
        return city

    def _title_case(self, s: str) -> str:
        # Avoid breaking things like "UFC" or "EDC"
        if s.isupper() and len(s) <= 5:
            return s
        return " ".join(w if w.isupper() else w.capitalize() for w in s.split())
