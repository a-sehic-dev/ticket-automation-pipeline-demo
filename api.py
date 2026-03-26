from __future__ import annotations

from fastapi import FastAPI
from pydantic import BaseModel

from database import TicketDatabase


class TicketOut(BaseModel):
    id: int
    event_name: str
    date: str
    location: str
    price: float
    available_tickets: int | None = None
    source_url: str
    scraped_at: str


def create_app(db_path: str = "tickets.db") -> FastAPI:
    app = FastAPI(
        title="Ticket Automation Pipeline Demo",
        version="1.0.0",
        description="Simulated ticket scraping + normalization + storage pipeline with API + Excel export.",
    )
    db = TicketDatabase(db_path)
    db.init_schema()

    @app.get("/tickets", response_model=list[TicketOut])
    def get_tickets() -> list[TicketOut]:
        return [TicketOut(**row) for row in db.fetch_all()]

    @app.get("/tickets/latest", response_model=list[TicketOut])
    def get_latest_tickets() -> list[TicketOut]:
        return [TicketOut(**row) for row in db.fetch_latest(limit=10)]

    return app


app = create_app()
