"""Search criteria model for filtering apartment listings."""

from datetime import datetime, timezone
from typing import TYPE_CHECKING

from sqlalchemy import Boolean, DateTime, ForeignKey, Integer, String
from sqlalchemy.dialects.postgresql import ARRAY
from sqlalchemy.orm import Mapped, mapped_column, relationship

from src.models.database import Base

if TYPE_CHECKING:
    from src.models.user import User


class SearchCriteria(Base):
    """Model representing a user's search criteria for apartments."""

    __tablename__ = "search_criteria"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    )

    # Search name/label
    name: Mapped[str] = mapped_column(String(100), nullable=False)

    # Location filters
    cities: Mapped[list[str] | None] = mapped_column(ARRAY(String))
    zip_codes: Mapped[list[str] | None] = mapped_column(ARRAY(String))
    neighborhoods: Mapped[list[str] | None] = mapped_column(ARRAY(String))

    # Craigslist area codes (sfc, eby, nby, sby, pen)
    craigslist_areas: Mapped[list[str] | None] = mapped_column(ARRAY(String))

    # Price range
    min_price: Mapped[int | None] = mapped_column(Integer)
    max_price: Mapped[int | None] = mapped_column(Integer)

    # Bedrooms/bathrooms
    min_bedrooms: Mapped[int | None] = mapped_column(Integer)
    max_bedrooms: Mapped[int | None] = mapped_column(Integer)
    min_bathrooms: Mapped[float | None] = mapped_column(Integer)
    max_bathrooms: Mapped[float | None] = mapped_column(Integer)

    # Square footage
    min_sqft: Mapped[int | None] = mapped_column(Integer)
    max_sqft: Mapped[int | None] = mapped_column(Integer)

    # Amenities and keywords
    required_amenities: Mapped[list[str] | None] = mapped_column(ARRAY(String))
    include_keywords: Mapped[list[str] | None] = mapped_column(ARRAY(String))
    exclude_keywords: Mapped[list[str] | None] = mapped_column(ARRAY(String))

    # Flags
    has_images: Mapped[bool] = mapped_column(Boolean, default=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)

    # Timestamps
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
    )

    # Relationships
    user: Mapped["User"] = relationship("User", back_populates="search_criteria")

    def __repr__(self) -> str:
        return f"<SearchCriteria(id={self.id}, name={self.name}, user_id={self.user_id})>"
