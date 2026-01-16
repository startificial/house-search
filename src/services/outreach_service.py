"""Outreach service for sending emails to landlords via SendGrid."""

import logging
from datetime import datetime, timezone

from sendgrid import SendGridAPIClient
from sendgrid.helpers.mail import Mail

from src.config import get_settings
from src.models import Apartment, Conversation, ConversationState, User

logger = logging.getLogger(__name__)
settings = get_settings()


class OutreachService:
    """Service for sending inquiry emails to landlords."""

    def __init__(self) -> None:
        self.sendgrid_client: SendGridAPIClient | None = None
        if settings.sendgrid_api_key:
            self.sendgrid_client = SendGridAPIClient(settings.sendgrid_api_key)

    def send_inquiry_email(
        self,
        user: User,
        apartment: Apartment,
        message: str,
        conversation: Conversation,
    ) -> bool:
        """Send an inquiry email to the landlord.

        Returns True if email was sent successfully.
        """
        if not self.sendgrid_client:
            logger.warning("SendGrid client not configured")
            return False

        # Determine recipient email
        to_email = apartment.reply_email or apartment.landlord_email
        if not to_email:
            logger.warning(f"No email available for apartment {apartment.id}")
            return False

        # Build subject line
        subject = f"Inquiry about your listing"
        if apartment.neighborhood:
            subject = f"Inquiry about your listing in {apartment.neighborhood}"
        elif apartment.address:
            subject = f"Inquiry about {apartment.address}"

        # Use user's email as reply-to if available
        from_email = settings.sendgrid_from_email
        reply_to = user.email or from_email

        try:
            mail = Mail(
                from_email=from_email,
                to_emails=to_email,
                subject=subject,
                plain_text_content=message,
            )

            if user.email:
                mail.reply_to = user.email

            response = self.sendgrid_client.send(mail)

            if response.status_code in (200, 201, 202):
                logger.info(f"Email sent to {to_email} for apartment {apartment.id}")

                # Update conversation state
                conversation.state = ConversationState.INQUIRY_SENT.value
                conversation.outreach_method = self._get_outreach_method(to_email)
                conversation.outreach_sent_at = datetime.now(timezone.utc)
                conversation.add_message("system", f"Inquiry sent to {to_email}")

                return True
            else:
                logger.error(
                    f"SendGrid returned status {response.status_code} for {to_email}"
                )
                return False

        except Exception as e:
            logger.error(f"Failed to send email to {to_email}: {e}")
            return False

    def _get_outreach_method(self, email: str) -> str:
        """Determine the outreach method based on email address."""
        if "craigslist.org" in email.lower():
            return "craigslist_relay"
        return "email"

    def can_send_inquiry(self, apartment: Apartment) -> tuple[bool, str]:
        """Check if we can send an inquiry for this apartment.

        Returns (can_send, reason).
        """
        if apartment.reply_email:
            return True, "craigslist_relay"
        if apartment.landlord_email:
            return True, "email"
        return False, "no_contact"


class ConversationHandler:
    """Handler for SMS conversation state machine."""

    def __init__(self, db, notification_service, outreach_service, message_generator):
        self.db = db
        self.notification_service = notification_service
        self.outreach_service = outreach_service
        self.message_generator = message_generator

    def get_active_conversation(self, user: User) -> Conversation | None:
        """Get the most recent active conversation for a user."""
        return (
            self.db.query(Conversation)
            .filter(
                Conversation.user_id == user.id,
                Conversation.state.in_([
                    ConversationState.AWAITING_RESPONSE.value,
                    ConversationState.PREVIEW_SENT.value,
                ]),
            )
            .order_by(Conversation.updated_at.desc())
            .first()
        )

    def handle_inquire(
        self,
        user: User,
        conversation: Conversation,
    ) -> str:
        """Handle INQUIRE command - generate and preview message."""
        apartment = conversation.apartment

        # Check if we can send an inquiry
        can_send, method = self.outreach_service.can_send_inquiry(apartment)
        if not can_send:
            return (
                "Sorry, I couldn't find contact info for this listing. "
                "You may need to contact them directly through Craigslist."
            )

        # Generate personalized message
        message = self.message_generator.generate_inquiry_message(user, apartment)
        conversation.generated_message = message
        conversation.state = ConversationState.PREVIEW_SENT.value
        conversation.add_message("user", "INQUIRE")
        conversation.add_message("assistant", f"Generated message preview:\n{message}")

        self.db.commit()

        response = f"Here's what I'll send:\n\n{message}\n\nReply SEND to confirm or EDIT to modify."
        return response

    def handle_send(
        self,
        user: User,
        conversation: Conversation,
    ) -> str:
        """Handle SEND command - send the generated message."""
        if not conversation.generated_message:
            return "No message to send. Please reply INQUIRE first to generate a message."

        apartment = conversation.apartment
        conversation.add_message("user", "SEND")

        success = self.outreach_service.send_inquiry_email(
            user=user,
            apartment=apartment,
            message=conversation.generated_message,
            conversation=conversation,
        )

        self.db.commit()

        if success:
            return "Inquiry sent! I'll let you know if they respond."
        else:
            return (
                "Failed to send the inquiry. "
                "You may need to contact them directly through the listing."
            )

    def handle_skip(
        self,
        user: User,
        conversation: Conversation,
    ) -> str:
        """Handle SKIP command - skip this listing."""
        conversation.state = ConversationState.SKIPPED.value
        conversation.add_message("user", "SKIP")
        self.db.commit()
        return "Skipped! I'll let you know about the next match."

    def handle_edit(
        self,
        user: User,
        conversation: Conversation,
    ) -> str:
        """Handle EDIT command - prompt for message changes."""
        return (
            "To edit, reply with your revised message. "
            "I'll show you a preview before sending."
        )

    def handle_custom_message(
        self,
        user: User,
        conversation: Conversation,
        message: str,
    ) -> str:
        """Handle a custom message (edited inquiry text)."""
        conversation.generated_message = message
        conversation.add_message("user", message)
        conversation.add_message("assistant", f"Updated message preview:\n{message}")

        self.db.commit()

        return f"Updated message:\n\n{message}\n\nReply SEND to confirm or continue editing."
