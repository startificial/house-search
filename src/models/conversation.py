"""Conversation model for tracking SMS state machine."""

from datetime import datetime, timezone
from enum import Enum
from typing import TYPE_CHECKING, Any

from sqlalchemy import DateTime, ForeignKey, Integer, String, Text
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship

from src.models.database import Base

if TYPE_CHECKING:
    from src.models.apartment import Apartment
    from src.models.user import User


class ConversationState(str, Enum):
    """States for the SMS conversation state machine."""

    IDLE = "idle"
    AWAITING_RESPONSE = "awaiting_response"
    PREVIEW_SENT = "preview_sent"
    INQUIRY_SENT = "inquiry_sent"
    SKIPPED = "skipped"


class Conversation(Base):
    """Model tracking SMS conversation state for a user-apartment pair."""

    __tablename__ = "conversations"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    )
    apartment_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("apartments.id", ondelete="CASCADE"), nullable=False
    )

    # State machine
    state: Mapped[str] = mapped_column(
        String(50), nullable=False, default=ConversationState.AWAITING_RESPONSE.value
    )

    # Generated message (stored when user asks to INQUIRE)
    generated_message: Mapped[str | None] = mapped_column(Text)

    # Outreach tracking
    outreach_method: Mapped[str | None] = mapped_column(
        String(50), comment="email or craigslist_relay"
    )
    outreach_sent_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    outreach_response: Mapped[str | None] = mapped_column(Text)
    outreach_response_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

    # Message history for context
    message_history: Mapped[list[dict[str, Any]] | None] = mapped_column(JSONB)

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
    user: Mapped["User"] = relationship("User", back_populates="conversations")
    apartment: Mapped["Apartment"] = relationship("Apartment")

    def __repr__(self) -> str:
        return (
            f"<Conversation(id={self.id}, user_id={self.user_id}, "
            f"apartment_id={self.apartment_id}, state={self.state})>"
        )

    def add_message(self, role: str, content: str) -> None:
        """Add a message to the conversation history."""
        if self.message_history is None:
            self.message_history = []
        self.message_history.append(
            {
                "role": role,
                "content": content,
                "timestamp": datetime.now(timezone.utc).isoformat(),
            }
        )


class Notification(Base):
    """Model tracking sent notifications."""

    __tablename__ = "notifications"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    )
    apartment_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("apartments.id", ondelete="CASCADE"), nullable=False
    )

    # Message details
    message_sid: Mapped[str | None] = mapped_column(String(100))  # Twilio message SID
    message_body: Mapped[str] = mapped_column(Text, nullable=False)

    # Status
    sent_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
    )
    delivered: Mapped[bool | None] = mapped_column(default=None)
    delivery_status: Mapped[str | None] = mapped_column(String(50))

    # Relationships
    user: Mapped["User"] = relationship("User", back_populates="notifications")
    apartment: Mapped["Apartment"] = relationship("Apartment")

    def __repr__(self) -> str:
        return f"<Notification(id={self.id}, user_id={self.user_id}, apartment_id={self.apartment_id})>"
