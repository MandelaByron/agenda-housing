"""Seed keyword rows from a JSON phrase list."""

import asyncio
import json
from pathlib import Path

import click

from app.commands import command, success
from app.db.session import get_db_context
from app.schemas.keyword import KeywordCreate
from app.services.keyword import KeywordService


@command("seed-keywords", help="Seed keyword rows from a JSON phrase list")
@click.option("--file", "file_path", default="data/keywords.json", type=click.Path(exists=True, dir_okay=False, path_type=Path), show_default=True)
def seed_keywords(file_path: Path) -> None:
    """Insert missing phrases; existing normalized phrases are skipped."""
    try:
        phrases = json.loads(file_path.read_text(encoding="utf-8"))
        if not isinstance(phrases, list) or not all(isinstance(p, str) for p in phrases):
            raise click.ClickException("Keyword seed JSON must be an array of strings")
        keywords = [KeywordCreate(phrase=phrase) for phrase in phrases]
    except (OSError, json.JSONDecodeError, ValueError) as exc:
        raise click.ClickException(str(exc)) from exc

    async def _seed() -> tuple[int, int]:
        async with get_db_context() as db:
            created, skipped = await KeywordService(db).bulk_create(keywords)
            return len(created), skipped

    created, skipped = asyncio.run(_seed())
    success(f"Keyword seed complete: {created} created, {skipped} already present.")
