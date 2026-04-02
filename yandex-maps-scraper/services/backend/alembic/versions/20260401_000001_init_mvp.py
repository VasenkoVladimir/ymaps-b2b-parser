"""init mvp

Revision ID: 20260401_000001
Revises:
Create Date: 2026-04-01
"""

from __future__ import annotations

from alembic import op
import sqlalchemy as sa


revision = "20260401_000001"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "search_jobs",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("status", sa.String(length=50), nullable=False, server_default="pending"),
        sa.Column("keywords_json", sa.JSON(), nullable=False),
        sa.Column("categories_json", sa.JSON(), nullable=False),
        sa.Column("region", sa.String(length=255), nullable=False),
        sa.Column("city", sa.String(length=255), nullable=False),
        sa.Column("max_results", sa.Integer(), nullable=True),
        sa.Column("max_scrolls", sa.Integer(), nullable=False),
        sa.Column("open_each_card", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column("save_raw_html", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("headless", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column("delay_min_ms", sa.Integer(), nullable=False),
        sa.Column("delay_max_ms", sa.Integer(), nullable=False),
        sa.Column("started_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("finished_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("progress_current", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("progress_total", sa.Integer(), nullable=True),
        sa.Column("last_message", sa.Text(), nullable=True),
        sa.Column("error_message", sa.Text(), nullable=True),
        sa.Column("log_path", sa.String(length=1024), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
    )

    op.create_table(
        "organizations",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("source", sa.String(length=100), nullable=False),
        sa.Column("source_org_id", sa.String(length=255), nullable=True),
        sa.Column("title", sa.String(length=500), nullable=False),
        sa.Column("primary_category", sa.String(length=255), nullable=True),
        sa.Column("all_categories_json", sa.JSON(), nullable=False),
        sa.Column("address_full", sa.String(length=1024), nullable=True),
        sa.Column("region", sa.String(length=255), nullable=True),
        sa.Column("city", sa.String(length=255), nullable=True),
        sa.Column("district", sa.String(length=255), nullable=True),
        sa.Column("metro", sa.String(length=255), nullable=True),
        sa.Column("phones_json", sa.JSON(), nullable=False),
        sa.Column("websites_json", sa.JSON(), nullable=False),
        sa.Column("social_links_json", sa.JSON(), nullable=False),
        sa.Column("hours_text", sa.Text(), nullable=True),
        sa.Column("hours_json", sa.JSON(), nullable=False),
        sa.Column("rating", sa.Float(), nullable=True),
        sa.Column("reviews_count", sa.Integer(), nullable=True),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column("features_json", sa.JSON(), nullable=False),
        sa.Column("coordinates_lat", sa.Float(), nullable=True),
        sa.Column("coordinates_lon", sa.Float(), nullable=True),
        sa.Column("source_url", sa.String(length=2048), nullable=True),
        sa.Column("search_query", sa.String(length=500), nullable=True),
        sa.Column("raw_html_path", sa.String(length=1024), nullable=True),
        sa.Column("raw_payload_json", sa.JSON(), nullable=False),
        sa.Column("first_seen_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("last_seen_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_organizations_source_org_id", "organizations", ["source_org_id"])

    op.create_table(
        "job_organization_links",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("job_id", sa.Integer(), sa.ForeignKey("search_jobs.id"), nullable=False),
        sa.Column("organization_id", sa.Integer(), sa.ForeignKey("organizations.id"), nullable=False),
        sa.Column("search_query", sa.String(length=500), nullable=False),
        sa.Column("position", sa.Integer(), nullable=True),
        sa.Column("discovered_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index(
        "ix_job_org_links_job_org",
        "job_organization_links",
        ["job_id", "organization_id"],
        unique=True,
    )

    op.create_table(
        "category_presets",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("name", sa.String(length=255), nullable=False, unique=True),
        sa.Column("categories_json", sa.JSON(), nullable=False),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
    )


def downgrade() -> None:
    op.drop_table("category_presets")
    op.drop_index("ix_job_org_links_job_org", table_name="job_organization_links")
    op.drop_table("job_organization_links")
    op.drop_index("ix_organizations_source_org_id", table_name="organizations")
    op.drop_table("organizations")
    op.drop_table("search_jobs")

