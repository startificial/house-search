"""Application configuration using Pydantic settings."""

from functools import lru_cache
from typing import Literal

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
    )

    # Database
    database_url: str = Field(
        default="postgresql://localhost:5432/housing_automation",
        description="PostgreSQL connection URL",
    )

    # Twilio
    twilio_account_sid: str = Field(default="", description="Twilio Account SID")
    twilio_auth_token: str = Field(default="", description="Twilio Auth Token")
    twilio_phone_number: str = Field(default="", description="Twilio phone number (E.164 format)")

    # SendGrid
    sendgrid_api_key: str = Field(default="", description="SendGrid API key")
    sendgrid_from_email: str = Field(
        default="noreply@example.com", description="SendGrid sender email"
    )

    # Anthropic
    anthropic_api_key: str = Field(default="", description="Anthropic API key")

    # Application
    app_env: Literal["development", "staging", "production"] = Field(
        default="development", description="Application environment"
    )
    log_level: Literal["DEBUG", "INFO", "WARNING", "ERROR"] = Field(
        default="INFO", description="Logging level"
    )
    base_url: str = Field(
        default="http://localhost:8000", description="Base URL for webhooks"
    )

    # Scraping
    scrape_delay_seconds: float = Field(
        default=1.5, description="Delay between scraping requests"
    )
    max_listings_per_area: int = Field(
        default=50, description="Maximum listings to fetch per area"
    )

    # Notification
    quiet_hours_start: int = Field(
        default=22, description="Start of quiet hours (24h format)"
    )
    quiet_hours_end: int = Field(
        default=8, description="End of quiet hours (24h format)"
    )


@lru_cache
def get_settings() -> Settings:
    """Get cached settings instance."""
    return Settings()
