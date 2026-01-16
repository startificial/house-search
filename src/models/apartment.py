"""Apartment model for storing scraped listings."""

from datetime import datetime, timezone
from typing import Any

from sqlalchemy import (
    Boolean,
    DateTime,
    Float,
    Index,
    Integer,
    String,
    Text,
)
from sqlalchemy.dialects.postgresql import ARRAY, JSONB
from sqlalchemy.orm import Mapped, mapped_column

from src.models.database import Base


class Apartment(Base):
    """Model representing a scraped apartment listing."""

    __tablename__ = "apartments"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)

    # Source identification
    source: Mapped[str] = mapped_column(String(50), nullable=False, default="craigslist")
    source_id: Mapped[str] = mapped_column(String(100), nullable=False, unique=True)
    url: Mapped[str] = mapped_column(String(500), nullable=False)

    # Location
    address: Mapped[str | None] = mapped_column(String(500))
    city: Mapped[str | None] = mapped_column(String(100))
    state: Mapped[str | None] = mapped_column(String(50))
    zip_code: Mapped[str | None] = mapped_column(String(20))
    neighborhood: Mapped[str | None] = mapped_column(String(100))
    latitude: Mapped[float | None] = mapped_column(Float)
    longitude: Mapped[float | None] = mapped_column(Float)

    # Listing details
    price: Mapped[int | None] = mapped_column(Integer)
    bedrooms: Mapped[int | None] = mapped_column(Integer)
    bathrooms: Mapped[float | None] = mapped_column(Float)
    square_feet: Mapped[int | None] = mapped_column(Integer)

    # Content
    title: Mapped[str] = mapped_column(String(500), nullable=False)
    description: Mapped[str | None] = mapped_column(Text)
    amenities: Mapped[list[str] | None] = mapped_column(ARRAY(String))
    images: Mapped[list[str] | None] = mapped_column(ARRAY(String))

    # Contact info
    landlord_email: Mapped[str | None] = mapped_column(String(200))
    landlord_phone: Mapped[str | None] = mapped_column(String(50))
    reply_email: Mapped[str | None] = mapped_column(String(200))  # CL anonymous relay

    # Additional data
    raw_data: Mapped[dict[str, Any] | None] = mapped_column(JSONB)

    # Timestamps
    date_posted: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    date_scraped: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
    )
    date_updated: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
    )

    # Status flags
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    notified: Mapped[bool] = mapped_column(Boolean, default=False)

    __table_args__ = (
        Index("ix_apartments_source_source_id", "source", "source_id"),
        Index("ix_apartments_city", "city"),
        Index("ix_apartments_price", "price"),
        Index("ix_apartments_bedrooms", "bedrooms"),
        Index("ix_apartments_date_scraped", "date_scraped"),
        Index("ix_apartments_is_active_notified", "is_active", "notified"),
    )

    def __repr__(self) -> str:
        return f"<Apartment(id={self.id}, source_id={self.source_id}, price=${self.price})>"
