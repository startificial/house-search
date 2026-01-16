"""Message generator service using Anthropic Claude API."""

import logging

import anthropic

from src.config import get_settings
from src.models import Apartment, User

logger = logging.getLogger(__name__)
settings = get_settings()


class MessageGenerator:
    """Service for generating personalized landlord inquiry messages."""

    def __init__(self) -> None:
        self.client: anthropic.Anthropic | None = None
        if settings.anthropic_api_key:
            self.client = anthropic.Anthropic(api_key=settings.anthropic_api_key)

    def generate_inquiry_message(
        self,
        user: User,
        apartment: Apartment,
    ) -> str:
        """Generate a personalized inquiry message for a landlord."""
        if not self.client:
            return self._generate_fallback_message(user, apartment)

        # Build the prompt
        prompt = self._build_prompt(user, apartment)

        try:
            message = self.client.messages.create(
                model="claude-3-5-sonnet-20241022",
                max_tokens=500,
                messages=[
                    {
                        "role": "user",
                        "content": prompt,
                    }
                ],
            )

            # Extract text from response
            response_text = ""
            for block in message.content:
                if hasattr(block, "text"):
                    response_text += block.text

            return response_text.strip()

        except Exception as e:
            logger.error(f"Claude API error: {e}")
            return self._generate_fallback_message(user, apartment)

    def _build_prompt(self, user: User, apartment: Apartment) -> str:
        """Build the prompt for Claude to generate an inquiry message."""
        profile = user.profile or {}

        # Listing details
        listing_info = []
        if apartment.address:
            listing_info.append(f"Address: {apartment.address}")
        elif apartment.neighborhood:
            listing_info.append(f"Location: {apartment.neighborhood}")

        if apartment.price:
            listing_info.append(f"Price: ${apartment.price:,}/month")
        if apartment.bedrooms:
            listing_info.append(f"Bedrooms: {apartment.bedrooms}")
        if apartment.bathrooms:
            listing_info.append(f"Bathrooms: {apartment.bathrooms}")
        if apartment.square_feet:
            listing_info.append(f"Square feet: {apartment.square_feet}")

        listing_details = "\n".join(listing_info)

        # Tenant details
        tenant_info = []
        tenant_info.append(f"Name: {user.name}")
        if profile.get("occupation"):
            tenant_info.append(f"Occupation: {profile['occupation']}")
        if profile.get("income_statement"):
            tenant_info.append(f"Income: {profile['income_statement']}")
        if profile.get("move_in_date"):
            tenant_info.append(f"Move-in date: {profile['move_in_date']}")
        if profile.get("pets"):
            tenant_info.append(f"Pets: {profile['pets']}")
        if profile.get("about_me"):
            tenant_info.append(f"About: {profile['about_me']}")

        tenant_details = "\n".join(tenant_info)

        prompt = f"""Write a brief, personalized email to a landlord expressing interest in their apartment listing.

LISTING DETAILS:
{listing_details}

TENANT INFORMATION:
{tenant_details}

GUIDELINES:
- Be professional but warm and personable
- Keep it to 2-3 short paragraphs
- Highlight the tenant's strengths as a renter
- Express genuine interest in the specific property
- Ask about scheduling a viewing
- Don't be overly formal or use generic phrases
- Don't include subject line, just the message body
- Sign off with just the first name

Write the inquiry email:"""

        return prompt

    def _generate_fallback_message(self, user: User, apartment: Apartment) -> str:
        """Generate a simple fallback message when Claude is unavailable."""
        profile = user.profile or {}
        first_name = user.name.split()[0] if user.name else "there"

        message = f"Hi,\n\n"
        message += f"I'm {user.name}"

        if profile.get("occupation"):
            message += f", a {profile['occupation']}"

        message += f", and I'm very interested in your listing"

        if apartment.neighborhood:
            message += f" in {apartment.neighborhood}"
        elif apartment.address:
            message += f" at {apartment.address}"

        message += ".\n\n"

        if profile.get("move_in_date"):
            message += f"I'm looking to move in around {profile['move_in_date']}. "

        message += "I would love to schedule a viewing at your earliest convenience.\n\n"
        message += f"Best,\n{first_name}"

        return message


def generate_message_for_apartment(user: User, apartment: Apartment) -> str:
    """Generate an inquiry message for a specific apartment."""
    generator = MessageGenerator()
    return generator.generate_inquiry_message(user, apartment)
