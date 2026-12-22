"""Focused tests for keyword schemas, service behavior, and API routes."""

from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock
from uuid import uuid4

import pytest

from app.core.exceptions import AlreadyExistsError, NotFoundError
from app.schemas.keyword import KeywordCreate, KeywordUpdate
from app.services.keyword import KeywordService


@pytest.mark.anyio
async def test_keyword_create_normalizes_and_persists_phrase():
    db = AsyncMock()
    service = KeywordService(db)
    service.repo.by_normalized_phrase = AsyncMock(return_value=None)
    service.repo.add = AsyncMock(side_effect=lambda keyword: keyword)

    keyword = await service.create(KeywordCreate(phrase="  Affordable   Housing "))

    assert keyword.phrase == "Affordable Housing"
    assert keyword.normalized_phrase == "affordable housing"
    assert keyword.is_active is True


@pytest.mark.anyio
async def test_keyword_create_rejects_duplicate_normalized_phrase():
    service = KeywordService(AsyncMock())
    service.repo.by_normalized_phrase = AsyncMock(return_value=object())

    with pytest.raises(AlreadyExistsError):
        await service.create(KeywordCreate(phrase="Housing"))


@pytest.mark.anyio
async def test_keyword_bulk_create_skips_existing_and_duplicate_input():
    service = KeywordService(AsyncMock())
    existing = SimpleNamespace(normalized_phrase="rent")
    service.repo.by_normalized_phrase = AsyncMock(side_effect=[existing, None])
    service.repo.add = AsyncMock(side_effect=lambda item: item)

    created, skipped = await service.bulk_create(
        [KeywordCreate(phrase="Rent"), KeywordCreate(phrase="Housing"), KeywordCreate(phrase=" housing ")]
    )

    assert [item.phrase for item in created] == ["Housing"]
    assert skipped == 2


@pytest.mark.anyio
async def test_keyword_update_normalizes_phrase_and_updates_flags():
    keyword = SimpleNamespace(id=uuid4(), phrase="Rent", normalized_phrase="rent", is_active=True)
    service = KeywordService(AsyncMock())
    service.repo.get = AsyncMock(return_value=keyword)
    service.repo.by_normalized_phrase = AsyncMock(return_value=None)
    service.repo.db.flush = AsyncMock()

    result = await service.update(keyword.id, KeywordUpdate(phrase="Tenant   Protection", is_active=False))

    assert result.normalized_phrase == "tenant protection"
    assert result.is_active is False


@pytest.mark.anyio
async def test_keyword_get_missing_raises_not_found():
    service = KeywordService(AsyncMock())
    service.repo.get = AsyncMock(return_value=None)

    with pytest.raises(NotFoundError):
        await service.get(uuid4())


@pytest.mark.anyio
async def test_keyword_list_endpoint_returns_items(client, mock_db_session):
    item = SimpleNamespace(
        id=uuid4(), phrase="Housing", normalized_phrase="housing", is_active=True,
        case_sensitive=False, whole_word=True, created_at=None, updated_at=None,
    )
    from app.api.routes.v1 import keywords

    keywords.KeywordService.list = AsyncMock(return_value=([item], 1))
    response = await client.get("/api/v1/keywords")
    assert response.status_code == 200
    assert response.json()["total"] == 1


@pytest.mark.anyio
async def test_ingestion_creates_document_and_recalculates_keywords():
    from app.services.ingestion import IngestionService
    from app.schemas.ingestion import IngestionDocument

    source = SimpleNamespace(id=uuid4())
    keyword = SimpleNamespace(id=uuid4(), phrase="housing", case_sensitive=False, whole_word=True)
    db = AsyncMock()
    service = IngestionService(db)
    service.repo.source_by_key = AsyncMock(return_value=source)
    service.repo.document = AsyncMock(return_value=None)
    service.repo.active_keywords = AsyncMock(return_value=[keyword])
    service.repo.save_document = AsyncMock()

    outcome, item_id = await service.ingest(
        "source", IngestionDocument(city="Woodside", meeting_title="Meeting", document_url="https://example.test/a", document_type="html", text="Affordable housing is discussed.")
    )

    assert outcome == "created"
    assert item_id
    spans = service.repo.save_document.await_args.args[2]
    assert len(spans) == 1
    assert spans[0][1:] == (11, 19, "housing")


@pytest.mark.anyio
async def test_ingestion_updates_existing_and_replaces_content_hash():
    from app.services.ingestion import IngestionService
    from app.schemas.ingestion import IngestionDocument
    import hashlib

    existing = SimpleNamespace(id=uuid4(), content_hash="old")
    source = SimpleNamespace(id=uuid4())
    db = AsyncMock()
    service = IngestionService(db)
    service.repo.source_by_key = AsyncMock(return_value=source)
    service.repo.document = AsyncMock(return_value=existing)
    service.repo.active_keywords = AsyncMock(return_value=[])
    service.repo.save_document = AsyncMock()
    text = "New complete agenda text"

    outcome, item_id = await service.ingest(
        "source", IngestionDocument(city="Woodside", meeting_title="Meeting", document_url="https://example.test/a", document_type="html", text=text)
    )

    assert outcome == "updated"
    assert item_id == existing.id
    assert existing.content_hash == hashlib.sha256(text.encode()).hexdigest()


@pytest.mark.anyio
async def test_ingestion_rejects_unknown_source():
    from app.services.ingestion import IngestionService
    from app.schemas.ingestion import IngestionDocument

    service = IngestionService(AsyncMock())
    service.repo.source_by_key = AsyncMock(return_value=None)
    doc = IngestionDocument(city="Woodside", meeting_title="Meeting", document_url="https://example.test/a", document_type="html", text="Full text")

    with pytest.raises(NotFoundError):
        await service.ingest("missing", doc)
