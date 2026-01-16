"""Initial schema

Revision ID: 001
Revises:
Create Date: 2025-01-16

"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision: str = "001"
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # Create apartments table
    op.create_table(
        "apartments",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("source", sa.String(length=50), nullable=False),
        sa.Column("source_id", sa.String(length=100), nullable=False),
        sa.Column("url", sa.String(length=500), nullable=False),
        sa.Column("address", sa.String(length=500), nullable=True),
        sa.Column("city", sa.String(length=100), nullable=True),
        sa.Column("state", sa.String(length=50), nullable=True),
        sa.Column("zip_code", sa.String(length=20), nullable=True),
        sa.Column("neighborhood", sa.String(length=100), nullable=True),
        sa.Column("latitude", sa.Float(), nullable=True),
        sa.Column("longitude", sa.Float(), nullable=True),
        sa.Column("price", sa.Integer(), nullable=True),
        sa.Column("bedrooms", sa.Integer(), nullable=True),
        sa.Column("bathrooms", sa.Float(), nullable=True),
        sa.Column("square_feet", sa.Integer(), nullable=True),
        sa.Column("title", sa.String(length=500), nullable=False),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column("amenities", postgresql.ARRAY(sa.String()), nullable=True),
        sa.Column("images", postgresql.ARRAY(sa.String()), nullable=True),
        sa.Column("landlord_email", sa.String(length=200), nullable=True),
        sa.Column("landlord_phone", sa.String(length=50), nullable=True),
        sa.Column("reply_email", sa.String(length=200), nullable=True),
        sa.Column("raw_data", postgresql.JSONB(astext_type=sa.Text()), nullable=True),
        sa.Column("date_posted", sa.DateTime(timezone=True), nullable=True),
        sa.Column("date_scraped", sa.DateTime(timezone=True), nullable=False),
        sa.Column("date_updated", sa.DateTime(timezone=True), nullable=False),
        sa.Column("is_active", sa.Boolean(), nullable=True),
        sa.Column("notified", sa.Boolean(), nullable=True),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("source_id"),
    )
    op.create_index("ix_apartments_bedrooms", "apartments", ["bedrooms"], unique=False)
    op.create_index("ix_apartments_city", "apartments", ["city"], unique=False)
    op.create_index("ix_apartments_date_scraped", "apartments", ["date_scraped"], unique=False)
    op.create_index(
        "ix_apartments_is_active_notified", "apartments", ["is_active", "notified"], unique=False
    )
    op.create_index("ix_apartments_price", "apartments", ["price"], unique=False)
    op.create_index(
        "ix_apartments_source_source_id", "apartments", ["source", "source_id"], unique=False
    )

    # Create users table
    op.create_table(
        "users",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("phone_number", sa.String(length=20), nullable=False),
        sa.Column("email", sa.String(length=200), nullable=True),
        sa.Column("name", sa.String(length=100), nullable=False),
        sa.Column(
            "profile",
            postgresql.JSONB(astext_type=sa.Text()),
            nullable=False,
            comment="User profile: occupation, income, move_in_date, about_me, pets, etc.",
        ),
        sa.Column("notifications_enabled", sa.Boolean(), nullable=True),
        sa.Column(
            "quiet_hours_start",
            sa.Integer(),
            nullable=True,
            comment="Start of quiet hours (0-23)",
        ),
        sa.Column(
            "quiet_hours_end", sa.Integer(), nullable=True, comment="End of quiet hours (0-23)"
        ),
        sa.Column("timezone", sa.String(length=50), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("is_active", sa.Boolean(), nullable=True),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("phone_number"),
    )

    # Create search_criteria table
    op.create_table(
        "search_criteria",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("user_id", sa.Integer(), nullable=False),
        sa.Column("name", sa.String(length=100), nullable=False),
        sa.Column("cities", postgresql.ARRAY(sa.String()), nullable=True),
        sa.Column("zip_codes", postgresql.ARRAY(sa.String()), nullable=True),
        sa.Column("neighborhoods", postgresql.ARRAY(sa.String()), nullable=True),
        sa.Column("craigslist_areas", postgresql.ARRAY(sa.String()), nullable=True),
        sa.Column("min_price", sa.Integer(), nullable=True),
        sa.Column("max_price", sa.Integer(), nullable=True),
        sa.Column("min_bedrooms", sa.Integer(), nullable=True),
        sa.Column("max_bedrooms", sa.Integer(), nullable=True),
        sa.Column("min_bathrooms", sa.Integer(), nullable=True),
        sa.Column("max_bathrooms", sa.Integer(), nullable=True),
        sa.Column("min_sqft", sa.Integer(), nullable=True),
        sa.Column("max_sqft", sa.Integer(), nullable=True),
        sa.Column("required_amenities", postgresql.ARRAY(sa.String()), nullable=True),
        sa.Column("include_keywords", postgresql.ARRAY(sa.String()), nullable=True),
        sa.Column("exclude_keywords", postgresql.ARRAY(sa.String()), nullable=True),
        sa.Column("has_images", sa.Boolean(), nullable=True),
        sa.Column("is_active", sa.Boolean(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )

    # Create conversations table
    op.create_table(
        "conversations",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("user_id", sa.Integer(), nullable=False),
        sa.Column("apartment_id", sa.Integer(), nullable=False),
        sa.Column("state", sa.String(length=50), nullable=False),
        sa.Column("generated_message", sa.Text(), nullable=True),
        sa.Column(
            "outreach_method",
            sa.String(length=50),
            nullable=True,
            comment="email or craigslist_relay",
        ),
        sa.Column("outreach_sent_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("outreach_response", sa.Text(), nullable=True),
        sa.Column("outreach_response_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("message_history", postgresql.JSONB(astext_type=sa.Text()), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["apartment_id"], ["apartments.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )

    # Create notifications table
    op.create_table(
        "notifications",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("user_id", sa.Integer(), nullable=False),
        sa.Column("apartment_id", sa.Integer(), nullable=False),
        sa.Column("message_sid", sa.String(length=100), nullable=True),
        sa.Column("message_body", sa.Text(), nullable=False),
        sa.Column("sent_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("delivered", sa.Boolean(), nullable=True),
        sa.Column("delivery_status", sa.String(length=50), nullable=True),
        sa.ForeignKeyConstraint(["apartment_id"], ["apartments.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )


def downgrade() -> None:
    op.drop_table("notifications")
    op.drop_table("conversations")
    op.drop_table("search_criteria")
    op.drop_table("users")
    op.drop_index("ix_apartments_source_source_id", table_name="apartments")
    op.drop_index("ix_apartments_price", table_name="apartments")
    op.drop_index("ix_apartments_is_active_notified", table_name="apartments")
    op.drop_index("ix_apartments_date_scraped", table_name="apartments")
    op.drop_index("ix_apartments_city", table_name="apartments")
    op.drop_index("ix_apartments_bedrooms", table_name="apartments")
    op.drop_table("apartments")
