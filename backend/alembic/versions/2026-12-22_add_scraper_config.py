"""Add source-specific scraper configuration."""

from typing import Sequence

from alembic import op
import sqlalchemy as sa

revision: str = "a9d23fb71e40"
down_revision: str | None = "0375a35b5815"
branch_labels: Sequence[str] | None = None
depends_on: Sequence[str] | None = None


def upgrade() -> None:
    op.add_column("scrape_sources", sa.Column("scraper_config", sa.JSON(), nullable=False, server_default=sa.text("'{}'")))
    op.alter_column("scrape_sources", "scraper_config", server_default=None)


def downgrade() -> None:
    op.drop_column("scrape_sources", "scraper_config")
