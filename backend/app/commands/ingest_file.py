"""Import a Scrapy JSON export directly into PostgreSQL."""

import asyncio
import json
from pathlib import Path
from typing import Any

import click
from pydantic import ValidationError as PydanticValidationError

from app.commands import command, error, success
from app.db.session import get_db_context
from app.schemas.ingestion import IngestionDocument
from app.services.ingestion import IngestionService


@command("ingest-json", help="Import scraped agenda documents from a JSON file")
@click.option("--file", "file_path", required=True, type=click.Path(exists=True, dir_okay=False, path_type=Path), help="Scrapy JSON export")
@click.option("--source-key", default=None, help="Override or supply a source key for legacy files")
@click.option("--scrape-run-id", default=None, help="Optional existing scrape run UUID")
@click.option("--dry-run", is_flag=True, help="Validate and preview without writing")
@click.option("--concurrency", default=5, type=click.IntRange(1, 5), show_default=True,
              help="Maximum parallel document transactions (up to DB pool size)")
def ingest_json(file_path: Path, source_key: str | None, scrape_run_id: str | None, dry_run: bool, concurrency: int) -> None:
    """Import either a Scrapy array or the API bulk request envelope."""
    try:
        raw: Any = json.loads(file_path.read_text(encoding="utf-8"))
        envelope_source_key = source_key
        if isinstance(raw, dict):
            envelope_source_key = raw.get("source_key", envelope_source_key)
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

    keyed_documents = [(envelope_source_key or doc.source_key, doc) for doc in documents]
    missing_keys = [index for index, (key, _) in enumerate(keyed_documents, start=1) if not key]
    if missing_keys:
        raise click.ClickException(f"Missing source_key on document(s): {', '.join(map(str, missing_keys))}")

    if dry_run:
        success(f"Validated {len(documents)} documents from {file_path}; no database changes made.")
        return

    async def _ingest() -> tuple[list[str], list[tuple[str, str]]]:
        semaphore = asyncio.Semaphore(concurrency)
        document_locks: dict[tuple[str, str], asyncio.Lock] = {}
        run_locks: dict[str, asyncio.Lock] = {}
        for key, doc in keyed_documents:
            identity = (key or "", doc.document_url)
            document_locks.setdefault(identity, asyncio.Lock())
            if run_id:
                run_locks.setdefault(str(run_id), asyncio.Lock())

        async def ingest_one(index: int, key: str, doc: IngestionDocument):
            identity = (key, doc.document_url)
            try:
                async with semaphore:
                    async with document_locks[identity]:
                        if run_id:
                            async with run_locks[str(run_id)]:
                                async with get_db_context() as db:
                                    outcome, item_id = await IngestionService(db).ingest(key, doc, run_id)
                        else:
                            async with get_db_context() as db:
                                outcome, item_id = await IngestionService(db).ingest(key, doc)
                return f"{key} {outcome}: {item_id}", None
            except Exception as exc:
                return None, (key, f"document #{index} {doc.document_url}: {exc}")

        gathered = await asyncio.gather(
            *(ingest_one(index, key or "", doc) for index, (key, doc) in enumerate(keyed_documents, 1))
        )
        successes = [result for result, failure in gathered if result is not None]
        failures = [failure for _, failure in gathered if failure is not None]
        return successes, failures

    try:
        results, failures = asyncio.run(_ingest())
    except Exception as exc:
        raise click.ClickException(str(exc)) from exc
    for key, failure in failures:
        error(f"{key}: {failure}")
    success(f"Ingested {len(results)} of {len(documents)} documents successfully.")
    if failures:
        raise click.ClickException(f"{len(failures)} document(s) failed")
