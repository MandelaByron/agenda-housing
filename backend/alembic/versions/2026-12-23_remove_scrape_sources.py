"""Move source identity onto agenda documents and scrape runs."""

from typing import Sequence

from alembic import op
import sqlalchemy as sa

revision: str = "c417d8a0926b"
down_revision: str | None = "0375a35b5815"
branch_labels: Sequence[str] | None = None
depends_on: Sequence[str] | None = None


def upgrade() -> None:
    op.add_column("agenda_items", sa.Column("source_key", sa.String(), nullable=True))
    op.add_column("agenda_items", sa.Column("city", sa.String(length=255), nullable=True))
    op.add_column("scrape_runs", sa.Column("source_key", sa.String(), nullable=True))
    op.execute("""
        UPDATE agenda_items AS item
        SET source_key = source.scraper_key,
            city = COALESCE(NULLIF(source.name, ''), source.scraper_key)
        FROM scrape_sources AS source
        WHERE item.source_id = source.id
    """)
    op.execute("""
        UPDATE scrape_runs AS run
        SET source_key = source.scraper_key
        FROM scrape_sources AS source
        WHERE run.source_id = source.id
    """)
    op.alter_column("agenda_items", "source_key", nullable=False)
    op.alter_column("agenda_items", "city", nullable=False)
    op.alter_column("scrape_runs", "source_key", nullable=False)
    op.drop_constraint("uq_agenda_source_url", "agenda_items", type_="unique")
    op.create_unique_constraint("uq_agenda_source_url", "agenda_items", ["source_key", "source_url"])
    op.create_index("agenda_items_source_key_idx", "agenda_items", ["source_key"])
    op.drop_constraint("agenda_items_source_id_fkey", "agenda_items", type_="foreignkey")
    op.drop_index("agenda_items_source_id_idx", table_name="agenda_items")
    op.drop_constraint("scrape_runs_source_id_fkey", "scrape_runs", type_="foreignkey")
    op.drop_index("scrape_runs_source_id_idx", table_name="scrape_runs")
    op.drop_column("agenda_items", "source_id")
    op.drop_column("scrape_runs", "source_id")
    op.create_index("scrape_runs_source_key_idx", "scrape_runs", ["source_key"])
    op.drop_index("scrape_sources_name_idx", table_name="scrape_sources")
    op.drop_index("scrape_sources_is_active_idx", table_name="scrape_sources")
    op.drop_table("scrape_sources")


def downgrade() -> None:
    raise NotImplementedError("Source table data cannot be reconstructed after downgrade")
