"""Text parser for SMS commands."""

import re
from enum import Enum


class SMSCommand(str, Enum):
    """Valid SMS commands."""

    INQUIRE = "inquire"
    SEND = "send"
    SKIP = "skip"
    EDIT = "edit"
    HELP = "help"
    STOP = "stop"
    STATUS = "status"
    UNKNOWN = "unknown"


def parse_sms_command(text: str) -> tuple[SMSCommand, str | None]:
    """Parse an SMS message into a command and optional argument.

    Returns (command, argument) tuple.
    """
    if not text:
        return SMSCommand.UNKNOWN, None

    text = text.strip()
    text_lower = text.lower()

    # Single-word commands
    command_map = {
        "inquire": SMSCommand.INQUIRE,
        "inquiry": SMSCommand.INQUIRE,
        "interested": SMSCommand.INQUIRE,
        "yes": SMSCommand.INQUIRE,
        "send": SMSCommand.SEND,
        "confirm": SMSCommand.SEND,
        "ok": SMSCommand.SEND,
        "skip": SMSCommand.SKIP,
        "pass": SMSCommand.SKIP,
        "no": SMSCommand.SKIP,
        "next": SMSCommand.SKIP,
        "edit": SMSCommand.EDIT,
        "change": SMSCommand.EDIT,
        "modify": SMSCommand.EDIT,
        "help": SMSCommand.HELP,
        "?": SMSCommand.HELP,
        "stop": SMSCommand.STOP,
        "unsubscribe": SMSCommand.STOP,
        "status": SMSCommand.STATUS,
    }

    # Check for exact match
    if text_lower in command_map:
        return command_map[text_lower], None

    # Check for command at start of message
    first_word = text_lower.split()[0] if text_lower.split() else ""
    if first_word in command_map:
        # Return rest of message as argument
        rest = text[len(first_word):].strip()
        return command_map[first_word], rest if rest else None

    # If message is longer than a typical command, treat as custom message
    if len(text) > 20:
        return SMSCommand.UNKNOWN, text

    return SMSCommand.UNKNOWN, text


def normalize_phone_number(phone: str) -> str:
    """Normalize a phone number to E.164 format (+1XXXXXXXXXX)."""
    # Remove all non-digit characters except leading +
    digits = re.sub(r"[^\d]", "", phone)

    # Handle various formats
    if len(digits) == 10:
        # US number without country code
        return f"+1{digits}"
    elif len(digits) == 11 and digits.startswith("1"):
        # US number with country code
        return f"+{digits}"
    elif phone.startswith("+"):
        # Already has country code
        return f"+{digits}"
    else:
        # Assume US if not clear
        return f"+1{digits}" if len(digits) <= 10 else f"+{digits}"


def format_phone_for_display(phone: str) -> str:
    """Format a phone number for display."""
    # Remove +1 and format as (XXX) XXX-XXXX
    digits = re.sub(r"[^\d]", "", phone)
    if digits.startswith("1") and len(digits) == 11:
        digits = digits[1:]

    if len(digits) == 10:
        return f"({digits[:3]}) {digits[3:6]}-{digits[6:]}"
    return phone


def truncate_for_sms(text: str, max_length: int = 1600) -> str:
    """Truncate text to fit in SMS (keeping under character limit)."""
    if len(text) <= max_length:
        return text

    # Truncate and add ellipsis
    return text[: max_length - 3] + "..."


def get_help_message() -> str:
    """Get the help message for SMS commands."""
    return """Housing Bot Commands:
- INQUIRE: Express interest in listing
- SEND: Send your inquiry message
- SKIP: Skip this listing
- EDIT: Modify your message
- STATUS: Check pending listings
- STOP: Unsubscribe from notifications

Reply to any listing notification to get started!"""
