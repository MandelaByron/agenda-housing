"""Import a Scrapy JSON export directly into PostgreSQL."""

import asyncio
import json
from pathlib import Path
from typing import Any

import click
from pydantic import ValidationError as PydanticValidationError

from app.commands import command, error, success
from app.core.exceptions import AppException
from app.db.session import get_db_context
from app.schemas.ingestion import IngestionDocument
from app.services.ingestion import IngestionService


@command("ingest-json", help="Import scraped agenda documents from a JSON file")
@click.option("--file", "file_path", required=True, type=click.Path(exists=True, dir_okay=False, path_type=Path), help="Scrapy JSON export")
@click.option("--source-key", required=True, help="Scrape source scraper_key")
@click.option("--scrape-run-id", default=None, help="Optional existing scrape run UUID")
@click.option("--dry-run", is_flag=True, help="Validate and preview without writing")
def ingest_json(file_path: Path, source_key: str, scrape_run_id: str | None, dry_run: bool) -> None:
    """Import either a Scrapy array or the API bulk request envelope."""
    try:
        raw: Any = json.loads(file_path.read_text(encoding="utf-8"))
        if isinstance(raw, dict):
            source_key = raw.get("source_key", source_key)
            scrape_run_id = raw.get("scrape_run_id", scrape_run_id)
            raw = raw.get("documents")
        if not isinstance(raw, list):
            raise click.ClickException("JSON must be a document array or an object with a documents array")
        documents = [IngestionDocument.model_validate(row) for row in raw]
    except (OSError, json.JSONDecodeError, PydanticValidationError) as exc:
        raise click.ClickException(str(exc)) from exc

    run_id = None
    if scrape_run_id:
        from uuid import UUID

        try:
            run_id = UUID(scrape_run_id)
        except ValueError as exc:
            raise click.ClickException("--scrape-run-id must be a UUID") from exc

    async def _ingest() -> list[str]:
        async with get_db_context() as db:
            service = IngestionService(db)
            results = []
            for doc in documents:
                outcome, item_id = await service.ingest(source_key, doc, run_id)
                results.append(f"{outcome}: {item_id}")
            return results

    if dry_run:
        success(f"Validated {len(documents)} documents from {file_path}; no database changes made.")
        return
    try:
        results = asyncio.run(_ingest())
    except AppException as exc:
        error(exc.message)
        raise click.ClickException(exc.message) from exc
    success(f"Ingested {len(results)} documents from {file_path}")
    for result in results:
        click.echo(f"  {result}")
