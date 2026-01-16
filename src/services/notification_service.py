"""Notification service for sending SMS via Twilio."""

import logging
from datetime import datetime

import pytz
from sqlalchemy.orm import Session
from twilio.rest import Client as TwilioClient

from src.config import get_settings
from src.models import Apartment, Conversation, ConversationState, Notification, User

logger = logging.getLogger(__name__)
settings = get_settings()


class NotificationService:
    """Service for sending SMS notifications via Twilio."""

    def __init__(self, db: Session) -> None:
        self.db = db
        self.twilio_client: TwilioClient | None = None

        if settings.twilio_account_sid and settings.twilio_auth_token:
            self.twilio_client = TwilioClient(
                settings.twilio_account_sid,
                settings.twilio_auth_token,
            )

    def is_quiet_hours(self, user: User) -> bool:
        """Check if current time is within user's quiet hours."""
        try:
            tz = pytz.timezone(user.timezone)
        except pytz.exceptions.UnknownTimeZoneError:
            tz = pytz.timezone("America/Los_Angeles")

        now = datetime.now(tz)
        current_hour = now.hour

        start = user.quiet_hours_start
        end = user.quiet_hours_end

        # Handle overnight quiet hours (e.g., 22:00 - 08:00)
        if start > end:
            return current_hour >= start or current_hour < end
        else:
            return start <= current_hour < end

    def format_notification_message(self, apartment: Apartment) -> str:
        """Format an apartment listing into an SMS message."""
        parts = []

        # Title with price
        if apartment.bedrooms:
            parts.append(f"New {apartment.bedrooms}BR")
        else:
            parts.append("New listing")

        if apartment.price:
            parts.append(f"for ${apartment.price:,}")

        # Location
        location_parts = []
        if apartment.neighborhood:
            location_parts.append(apartment.neighborhood)
        elif apartment.city:
            location_parts.append(apartment.city)

        if location_parts:
            parts.append(f"in {', '.join(location_parts)}")

        message = " ".join(parts) + "!"

        # Add address if available
        if apartment.address:
            message += f"\n📍 {apartment.address}"

        # Add link
        if apartment.url:
            # Shorten the URL display
            message += f"\n🔗 {apartment.url}"

        # Add call to action
        message += "\n\nReply INQUIRE or SKIP"

        return message

    def send_notification(
        self,
        user: User,
        apartment: Apartment,
    ) -> Notification | None:
        """Send an SMS notification for an apartment listing."""
        if not self.twilio_client:
            logger.warning("Twilio client not configured, skipping SMS")
            return None

        if not user.notifications_enabled:
            logger.debug(f"Notifications disabled for user {user.id}")
            return None

        if self.is_quiet_hours(user):
            logger.debug(f"Quiet hours for user {user.id}, skipping notification")
            return None

        message_body = self.format_notification_message(apartment)

        try:
            twilio_message = self.twilio_client.messages.create(
                body=message_body,
                from_=settings.twilio_phone_number,
                to=user.phone_number,
            )

            # Create notification record
            notification = Notification(
                user_id=user.id,
                apartment_id=apartment.id,
                message_sid=twilio_message.sid,
                message_body=message_body,
            )
            self.db.add(notification)

            # Create conversation for tracking responses
            conversation = Conversation(
                user_id=user.id,
                apartment_id=apartment.id,
                state=ConversationState.AWAITING_RESPONSE.value,
            )
            conversation.add_message("assistant", message_body)
            self.db.add(conversation)

            # Mark apartment as notified (for this user)
            # Note: In production, you might want per-user notification tracking
            apartment.notified = True

            self.db.commit()

            logger.info(
                f"Sent notification to {user.phone_number} for apartment {apartment.id}"
            )
            return notification

        except Exception as e:
            logger.error(f"Failed to send SMS to {user.phone_number}: {e}")
            self.db.rollback()
            return None

    def send_message(self, to_number: str, body: str) -> str | None:
        """Send a generic SMS message. Returns message SID or None."""
        if not self.twilio_client:
            logger.warning("Twilio client not configured")
            return None

        try:
            message = self.twilio_client.messages.create(
                body=body,
                from_=settings.twilio_phone_number,
                to=to_number,
            )
            return message.sid
        except Exception as e:
            logger.error(f"Failed to send SMS to {to_number}: {e}")
            return None


def send_notifications_for_matches(
    db: Session,
    user: User,
    apartments: list[Apartment],
) -> int:
    """Send notifications for matched apartments to a user.

    Returns the number of notifications sent.
    """
    service = NotificationService(db)
    sent_count = 0

    for apartment in apartments:
        notification = service.send_notification(user, apartment)
        if notification:
            sent_count += 1

    return sent_count
