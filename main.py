from __future__ import annotations

import argparse
import logging
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import uvicorn

from api import create_app
from database import TicketDatabase
from exporter import ExcelExporter
from parser import TicketParser
from scraper import TicketScraper


def configure_logging(level: str = "INFO") -> None:
    logging.basicConfig(
        level=getattr(logging, level.upper(), logging.INFO),
        format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
    )


def run_pipeline(
    *,
    db_path: str,
    excel_path: str,
    scrape_limit: int,
    seed: int,
) -> dict[str, Any]:
    log = logging.getLogger("ticket_pipeline")
    scraper = TicketScraper(seed=seed)
    parser = TicketParser()
    db = TicketDatabase(db_path)
    exporter = ExcelExporter()

    db.init_schema()

    log.info("Scraping listings (limit=%s, seed=%s)...", scrape_limit, seed)
    raw = scraper.scrape(limit=scrape_limit)
    log.info("Scraped %s raw listings", len(raw))

    log.info("Parsing and normalizing listings...")
    parsed = parser.parse_many(raw)
    log.info("Parsed %s listings", len(parsed))

    scraped_at = datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")
    log.info("Persisting to SQLite (db=%s)...", db_path)
    inserted = db.insert_many(parsed, scraped_at=scraped_at)
    log.info("Inserted %s rows", inserted)

    log.info("Exporting Excel snapshot (path=%s)...", excel_path)
    rows = db.fetch_all()
    out = exporter.export_tickets(rows, output_path=excel_path)
    log.info("Excel export written: %s", out)

    return {"raw": len(raw), "parsed": len(parsed), "inserted": inserted, "excel": str(out)}


def main() -> None:
    parser = argparse.ArgumentParser(prog="ticket-automation-pipeline-demo")
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_run = sub.add_parser("run", help="Run scraper->parse->SQLite->Excel export")
    p_run.add_argument("--db", default="tickets.db", help="SQLite DB path")
    p_run.add_argument("--excel", default=str(Path("exports") / "tickets.xlsx"), help="Output Excel path")
    p_run.add_argument("--limit", type=int, default=40, help="How many listings to simulate scraping")
    p_run.add_argument("--seed", type=int, default=42, help="RNG seed for deterministic output")
    p_run.add_argument("--log-level", default="INFO", help="Logging level (DEBUG, INFO, WARNING, ERROR)")

    p_api = sub.add_parser("api", help="Run FastAPI server against the SQLite DB")
    p_api.add_argument("--db", default="tickets.db", help="SQLite DB path")
    p_api.add_argument("--host", default="127.0.0.1", help="Bind host")
    p_api.add_argument("--port", type=int, default=8000, help="Bind port")
    p_api.add_argument("--reload", action="store_true", help="Auto-reload on code changes")
    p_api.add_argument("--log-level", default="INFO", help="Logging level (DEBUG, INFO, WARNING, ERROR)")

    args = parser.parse_args()

    configure_logging(args.log_level)

    if args.cmd == "run":
        run_pipeline(db_path=args.db, excel_path=args.excel, scrape_limit=args.limit, seed=args.seed)
        logging.getLogger("ticket_pipeline").info(
            "Done. Start the API with: python main.py api --db %s", args.db
        )
        return

    if args.cmd == "api":
        app = create_app(db_path=args.db)
        uvicorn.run(app, host=args.host, port=args.port, reload=args.reload, log_level=args.log_level.lower())
        return


if __name__ == "__main__":
    main()
