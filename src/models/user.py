"""User model for managing notification recipients."""

from datetime import datetime, timezone
from typing import Any

from sqlalchemy import Boolean, DateTime, Integer, String
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship

from src.models.database import Base


class User(Base):
    """Model representing a user who receives notifications."""

    __tablename__ = "users"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)

    # Contact info (phone in E.164 format: +14155551234)
    phone_number: Mapped[str] = mapped_column(String(20), unique=True, nullable=False)
    email: Mapped[str | None] = mapped_column(String(200))
    name: Mapped[str] = mapped_column(String(100), nullable=False)

    # Profile for generating personalized messages
    profile: Mapped[dict[str, Any]] = mapped_column(
        JSONB,
        nullable=False,
        default=dict,
        comment="User profile: occupation, income, move_in_date, about_me, pets, etc.",
    )

    # Notification settings
    notifications_enabled: Mapped[bool] = mapped_column(Boolean, default=True)
    quiet_hours_start: Mapped[int] = mapped_column(
        Integer, default=22, comment="Start of quiet hours (0-23)"
    )
    quiet_hours_end: Mapped[int] = mapped_column(
        Integer, default=8, comment="End of quiet hours (0-23)"
    )
    timezone: Mapped[str] = mapped_column(String(50), default="America/Los_Angeles")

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

    # Status
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)

    # Relationships
    search_criteria = relationship(
        "SearchCriteria", back_populates="user", cascade="all, delete-orphan"
    )
    conversations = relationship(
        "Conversation", back_populates="user", cascade="all, delete-orphan"
    )
    notifications = relationship(
        "Notification", back_populates="user", cascade="all, delete-orphan"
    )

    def __repr__(self) -> str:
        return f"<User(id={self.id}, name={self.name}, phone={self.phone_number})>"

    @property
    def display_name(self) -> str:
        """Get display name for use in messages."""
        return self.name.split()[0] if self.name else "there"
