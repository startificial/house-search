"""Twilio webhook endpoints for incoming SMS."""

import logging

from fastapi import APIRouter, Depends, Form, Request, Response
from sqlalchemy.orm import Session
from twilio.twiml.messaging_response import MessagingResponse

from src.models import ConversationState, User, get_db
from src.services.message_generator import MessageGenerator
from src.services.notification_service import NotificationService
from src.services.outreach_service import ConversationHandler, OutreachService
from src.utils.text_parser import SMSCommand, get_help_message, normalize_phone_number, parse_sms_command

logger = logging.getLogger(__name__)

router = APIRouter(tags=["webhooks"])


@router.post("/sms/incoming")
async def incoming_sms(
    request: Request,
    From: str = Form(...),
    Body: str = Form(...),
    db: Session = Depends(get_db),
) -> Response:
    """Handle incoming SMS from Twilio."""
    # Normalize phone number
    phone_number = normalize_phone_number(From)
    message_body = Body.strip()

    logger.info(f"Incoming SMS from {phone_number}: {message_body[:50]}...")

    # Get or create user
    user = db.query(User).filter(User.phone_number == phone_number).first()

    if not user:
        # Unknown number - send help message
        response = MessagingResponse()
        response.message(
            "Welcome to Housing Bot! You're not registered yet. "
            "Please contact the administrator to set up your account."
        )
        return Response(content=str(response), media_type="application/xml")

    # Parse the command
    command, argument = parse_sms_command(message_body)

    # Initialize services
    notification_service = NotificationService(db)
    outreach_service = OutreachService()
    message_generator = MessageGenerator()
    handler = ConversationHandler(
        db=db,
        notification_service=notification_service,
        outreach_service=outreach_service,
        message_generator=message_generator,
    )

    # Handle the command
    response_text = handle_command(
        command=command,
        argument=argument,
        user=user,
        handler=handler,
        db=db,
    )

    # Send response
    response = MessagingResponse()
    response.message(response_text)

    return Response(content=str(response), media_type="application/xml")


def handle_command(
    command: SMSCommand,
    argument: str | None,
    user: User,
    handler: ConversationHandler,
    db: Session,
) -> str:
    """Handle an SMS command and return response text."""
    # Get active conversation
    conversation = handler.get_active_conversation(user)

    # Handle commands that don't require active conversation
    if command == SMSCommand.HELP:
        return get_help_message()

    if command == SMSCommand.STOP:
        user.notifications_enabled = False
        db.commit()
        return "You've been unsubscribed from notifications. Reply START to re-enable."

    if command == SMSCommand.STATUS:
        if conversation:
            apt = conversation.apartment
            return (
                f"Pending listing: {apt.title[:50]}...\n"
                f"Price: ${apt.price:,}\n"
                f"Status: {conversation.state}\n"
                f"Reply INQUIRE, SKIP, or HELP"
            )
        return "No pending listings. I'll notify you when I find matches!"

    # Commands that require active conversation
    if not conversation:
        return (
            "No active listing to respond to. "
            "I'll send you a notification when I find a match!"
        )

    if command == SMSCommand.INQUIRE:
        return handler.handle_inquire(user, conversation)

    if command == SMSCommand.SEND:
        if conversation.state != ConversationState.PREVIEW_SENT.value:
            return "Please reply INQUIRE first to generate a message preview."
        return handler.handle_send(user, conversation)

    if command == SMSCommand.SKIP:
        return handler.handle_skip(user, conversation)

    if command == SMSCommand.EDIT:
        if conversation.state != ConversationState.PREVIEW_SENT.value:
            return "Please reply INQUIRE first to generate a message to edit."
        return handler.handle_edit(user, conversation)

    # Unknown command - check if it's a custom message edit
    if argument and conversation.state == ConversationState.PREVIEW_SENT.value:
        return handler.handle_custom_message(user, conversation, argument)

    return (
        "I didn't understand that. Reply INQUIRE to express interest, "
        "SKIP to pass, or HELP for all commands."
    )


@router.post("/sms/status")
async def sms_status_callback(
    request: Request,
    MessageSid: str = Form(...),
    MessageStatus: str = Form(...),
    db: Session = Depends(get_db),
) -> Response:
    """Handle SMS delivery status callbacks from Twilio."""
    logger.info(f"SMS status update: {MessageSid} -> {MessageStatus}")

    # Update notification status in database
    from src.models import Notification

    notification = (
        db.query(Notification).filter(Notification.message_sid == MessageSid).first()
    )

    if notification:
        notification.delivery_status = MessageStatus
        notification.delivered = MessageStatus in ("delivered", "sent")
        db.commit()

    return Response(content="OK", media_type="text/plain")
