# ticket-automation-pipeline-demo

Portfolio-style mini system that simulates a real ticket scraping + automation pipeline (similar to resale/ecommerce ingestion workflows).

## What this project does

End-to-end flow:

- **Scrape (simulated)**: generates semi-messy ticket listings like a real upstream source would (inconsistent price/date/location formats).
- **Parse/normalize**: converts raw text into clean, typed records (price → float, date → ISO 8601 UTC, location → standardized format).
- **Persist**: stores normalized records in **SQLite** (`tickets` table).
- **Serve**: exposes a **FastAPI** service to query tickets.
- **Export**: exports the current dataset to a formatted **Excel** workbook (`.xlsx`).

## Project structure

- `main.py`: CLI entrypoint; runs the pipeline or starts the API server.
- `scraper.py`: simulated scraper producing raw listings (intentionally messy).
- `parser.py`: normalization + validation into a clean `TicketListing` model.
- `database.py`: SQLite schema + insert + query helpers.
- `api.py`: FastAPI app (`/tickets`, `/tickets/latest`).
- `exporter.py`: Excel exporter with formatting.
- `requirements.txt`: dependencies.

## Architecture (high level)

This is structured like a real ingestion pipeline:

1. **Source adapter** (`TicketScraper`) produces raw, source-shaped payloads.
2. **Normalization layer** (`TicketParser`) is responsible for data quality and typing.
3. **Storage layer** (`TicketDatabase`) handles schema, indexing, and data access.
4. **Serving layer** (`FastAPI`) reads from the same SQLite DB for simple deployment.
5. **Reporting/export** (`ExcelExporter`) outputs a consumable business artifact.

Each stage logs progress, and the components are intentionally modular so you can swap:
- scraper → real HTTP client + retries + proxies
- SQLite → Postgres
- export → S3 uploads / BI feeds

## Setup

Create a virtual environment and install deps:

```bash
python -m venv .venv

# Windows PowerShell
.venv\Scripts\Activate.ps1

pip install -r requirements.txt
```

## Run the pipeline (scrape → parse → SQLite → Excel)

```bash
python main.py run --limit 40
```

Artifacts:
- **SQLite DB**: `tickets.db`
- **Excel export**: `exports/tickets.xlsx`

You can point outputs elsewhere:

```bash
python main.py run --db data/tickets.db --excel exports/tickets.xlsx --limit 75 --seed 123
```

## Run the API

First generate data (if you haven’t yet):

```bash
python main.py run
```

Then start the API:

```bash
python main.py api --db tickets.db --host 127.0.0.1 --port 8000
```

Endpoints:
- `GET /tickets`: all tickets
- `GET /tickets/latest`: latest 10 tickets

Interactive docs:
- `http://127.0.0.1:8000/docs`

## Notes / production-readiness cues

- **Data normalization is explicit** (price/date/location parsing) rather than assuming clean upstream data.
- **SQLite schema includes indices** to keep queries responsive as data grows.
- **Separate modules** keep responsibilities clear (scrape vs parse vs store vs serve vs export).
- **Logging** is present at each pipeline step for traceability.

## Next steps (if you want to extend)

- Add real HTTP scraping + backoff + rate limiting + user-agent rotation
- Add deduping by `(event_name, date, location, source_url)` with an upsert strategy
- Add pagination + filters to the API (date range, location, max price)
- Add background scheduling (APScheduler / Celery) for periodic ingestion
