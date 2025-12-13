import json
from functools import lru_cache
from typing import List, Optional

from pydantic import Field, Json, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class FirebaseSettings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    credentials_path: Optional[str] = Field(
        default=None,
        validation_alias="FIREBASE_CREDENTIALS_PATH",
        description="Absolute path to the Firebase service account json file.",
    )
    credentials_json: Optional[Json[dict]] = Field(
        default=None,
        validation_alias="FIREBASE_CREDENTIALS_JSON",
        description="Service account JSON payload encoded as string.",
    )
    project_id: Optional[str] = Field(
        default=None,
        validation_alias="FIREBASE_PROJECT_ID",
        description="Target Firebase/GCP project id.",
    )

class AppSettings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    environment: str = Field(default="local", validation_alias="APP_ENV")
    firebase: FirebaseSettings = Field(default_factory=FirebaseSettings)
    token_encryption_key: str = Field(..., validation_alias="TOKEN_ENCRYPTION_KEY")
    google_oauth_client_id: str = Field(..., validation_alias="GOOGLE_OAUTH_CLIENT_ID")
    google_oauth_client_secret: str = Field(..., validation_alias="GOOGLE_OAUTH_CLIENT_SECRET")
    google_oauth_redirect_uri: Optional[str] = Field(
        default=None, validation_alias="GOOGLE_OAUTH_REDIRECT_URI"
    )
    google_oauth_scopes: List[str] = Field(
        default_factory=lambda: [
            "https://www.googleapis.com/auth/gmail.modify",
            "https://www.googleapis.com/auth/gmail.send",
            "https://www.googleapis.com/auth/gmail.readonly",
        ],
        validation_alias="GOOGLE_OAUTH_SCOPES",
    )
    gmail_pubsub_topic: Optional[str] = Field(
        default=None,
        validation_alias="GMAIL_PUBSUB_TOPIC",
        description="Nome completo del topic Pub/Sub per Gmail Watch (es: projects/PROJECT_ID/topics/TOPIC_NAME)",
    )
    gemini_api_key: Optional[str] = Field(
        default=None,
        validation_alias="GEMINI_API_KEY",
        description="Chiave API per Google Gemini",
    )
    # Booking.com API Settings
    booking_api_username: Optional[str] = Field(
        default=None,
        validation_alias="BOOKING_API_USERNAME",
        description="Username Machine Account Booking.com",
    )
    booking_api_password: Optional[str] = Field(
        default=None,
        validation_alias="BOOKING_API_PASSWORD",
        description="Password Machine Account Booking.com",
    )
    booking_messaging_api_base_url: str = Field(
        default="https://supply-xml.booking.com/messaging",
        validation_alias="BOOKING_MESSAGING_API_BASE_URL",
        description="Base URL per Booking.com Messaging API",
    )
    booking_reservation_api_base_url: str = Field(
        default="https://secure-supply-xml.booking.com/hotels/ota/",
        validation_alias="BOOKING_RESERVATION_API_BASE_URL",
        description="Base URL per Booking.com Reservation API",
    )
    booking_api_version: str = Field(
        default="1.2",
        validation_alias="BOOKING_API_VERSION",
        description="Versione API Booking.com (1.0 o 1.2)",
    )
    booking_polling_interval_reservations: int = Field(
        default=20,
        validation_alias="BOOKING_POLLING_INTERVAL_RESERVATIONS",
        description="Intervallo polling prenotazioni in secondi (raccomandato: 20s)",
    )
    booking_polling_interval_messages: int = Field(
        default=60,
        validation_alias="BOOKING_POLLING_INTERVAL_MESSAGES",
        description="Intervallo polling messaggi in secondi (30-60s)",
    )
    # Smoobu API Settings
    smoobu_api_key: Optional[str] = Field(
        default=None,
        validation_alias="SMOOBU_API_KEY",
        description="API Key per Smoobu API",
    )
    smoobu_api_base_url: str = Field(
        default="https://login.smoobu.com",
        validation_alias="SMOOBU_API_BASE_URL",
        description="Base URL per Smoobu API",
    )
    smoobu_polling_interval_reservations: int = Field(
        default=60,
        validation_alias="SMOOBU_POLLING_INTERVAL_RESERVATIONS",
        description="Intervallo polling prenotazioni Smoobu in secondi (default: 60s)",
    )
    # Scidoo API Settings
    scidoo_api_base_url: str = Field(
        default="https://www.scidoo.com/api/v1",
        validation_alias="SCIDOO_API_BASE_URL",
        description="Base URL per Scidoo API",
    )
    scidoo_polling_interval: int = Field(
        default=30,
        validation_alias="SCIDOO_POLLING_INTERVAL",
        description="Intervallo polling prenotazioni Scidoo in secondi (default: 30s)",
    )
    # SMTP Settings for PM notifications
    smtp_host: Optional[str] = Field(
        default=None,
        validation_alias="SMTP_HOST",
        description="SMTP server host per invio email notifiche PM",
    )
    smtp_port: int = Field(
        default=587,
        validation_alias="SMTP_PORT",
        description="SMTP server port (default: 587 per TLS)",
    )
    smtp_user: Optional[str] = Field(
        default=None,
        validation_alias="SMTP_USER",
        description="Username SMTP per autenticazione",
    )
    smtp_password: Optional[str] = Field(
        default=None,
        validation_alias="SMTP_PASSWORD",
        description="Password SMTP per autenticazione",
    )
    smtp_from_email: str = Field(
        default="noreply@giovi.ai",
        validation_alias="SMTP_FROM_EMAIL",
        description="Email mittente per notifiche PM",
    )
    giovi_ai_email_address: Optional[str] = Field(
        default=None,
        validation_alias="GIOVI_AI_EMAIL_ADDRESS",
        description="Email Gmail autorizzata per invio notifiche PM (es: fr.brufani@gmail.com)",
    )

    @field_validator("google_oauth_scopes", mode="before")
    @classmethod
    def parse_scopes(cls, value: object) -> List[str]:
        if value is None:
            return []
        if isinstance(value, list):
            return value
        if isinstance(value, str):
            # accept comma separated values or JSON array
            value = value.strip()
            if not value:
                return []
            if value.startswith("["):
                parsed = json.loads(value)
                if not isinstance(parsed, list):
                    raise TypeError("GOOGLE_OAUTH_SCOPES JSON must be an array")
                return [str(item) for item in parsed]
            return [scope.strip() for scope in value.split(",") if scope.strip()]
        raise TypeError("Unsupported GOOGLE_OAUTH_SCOPES format")


@lru_cache
def get_settings() -> AppSettings:
    return AppSettings()

