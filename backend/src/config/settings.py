"""Configuration management using Pydantic settings."""

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    # Gmail credentials
    email_address: str = Field(..., description="Gmail address to monitor")
    email_password: str = Field(..., description="Gmail app password (16 chars)")

    # Gemini API
    gemini_api_key: str = Field(..., description="Google Gemini API key")

    # Database
    database_url: str = Field(
        default="sqlite:///./newsletter_monitor.db",
        description="Database connection URL",
    )

    # Logging
    log_level: str = Field(default="INFO", description="Logging level")

    # Gmail IMAP settings
    imap_server: str = Field(default="imap.gmail.com", description="IMAP server")
    imap_port: int = Field(default=993, description="IMAP SSL port")

    # Agent settings
    agent_model: str = Field(
        default="gemini-2.0-flash-exp",
        description="Gemini model for classification",
    )
    agent_temperature: float = Field(
        default=0.1,
        description="LLM temperature (lower = more deterministic)",
    )


# Global settings instance
settings = Settings()
