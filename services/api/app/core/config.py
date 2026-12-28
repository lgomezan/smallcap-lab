from functools import lru_cache
from pathlib import Path
from typing import Literal, Self

from pydantic import Field, SecretStr, field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict
from sqlalchemy import make_url

REPO_ROOT = Path(__file__).resolve().parents[4]


class Settings(BaseSettings):
    """Runtime configuration. Real environment variables win over the root .env file."""

    model_config = SettingsConfigDict(
        env_prefix="SCL_", env_file=REPO_ROOT / ".env", extra="ignore", hide_input_in_errors=True
    )

    data_dir: Path = REPO_ROOT / "data"  # price files; they can be rebuilt or imported again
    env: Literal["local", "test", "production"] = "local"
    database_url: str = Field(description="postgresql+psycopg://user:password@host:port/db")
    web_origins: str = "http://localhost:3000,http://127.0.0.1:3000"
    registration_enabled: bool = False
    cookie_secure: bool = False

    # Shared with the web server. Whoever does not know it gets no answer, so the API may have a
    # public address. Without it, any program that reaches the API can ask.
    proxy_secret: SecretStr = SecretStr("")

    backtest_worker: bool = True  # off if another process of this program does the backtests

    session_absolute_days: int = Field(default=14, ge=1, le=90)
    session_idle_hours: int = Field(default=72, ge=1)

    auth_window_minutes: int = Field(default=15, ge=1)
    auth_max_attempts_per_email: int = Field(default=10, ge=1)
    auth_max_attempts_per_ip: int = Field(default=30, ge=1)

    # Name and email that identify the owner before the SEC, which asks for them. Sent to the SEC.
    sec_contact: str = Field(default="", pattern=r"^([ -~]{1,80} )?[!-?A-~]+@[!-?A-~]+$|^$")

    # AI mentor: off until the owner sets the key, the model, its prices and a monthly budget.
    mentor_api_key: SecretStr = SecretStr("")
    mentor_model: str = ""
    mentor_input_usd_per_mtok: float = Field(default=0, ge=0)
    mentor_output_usd_per_mtok: float = Field(default=0, ge=0)
    mentor_monthly_budget_usd: float = Field(default=0, ge=0)
    mentor_daily_ai_answers_per_user: int = Field(default=20, ge=0)

    @property
    def mentor_configured(self) -> bool:
        return bool(
            self.mentor_api_key.get_secret_value()
            and self.mentor_model
            and self.mentor_input_usd_per_mtok
            and self.mentor_output_usd_per_mtok
            and self.mentor_monthly_budget_usd
        )

    @property
    def allowed_origins(self) -> frozenset[str]:
        return frozenset(o.strip().rstrip("/") for o in self.web_origins.split(",") if o.strip())

    @property
    def session_cookie_name(self) -> str:
        # The __Host- prefix makes browsers enforce Secure, Path=/ and no Domain.
        return "__Host-scl_session" if self.cookie_secure else "scl_session"

    @field_validator("database_url")
    @classmethod
    def _with_our_driver(cls, url: str) -> str:
        """Hosting services write the address without the driver."""
        scheme, separator, rest = url.partition("://")
        plain = scheme in ("postgres", "postgresql")
        return f"postgresql+psycopg{separator}{rest}" if plain else url

    @model_validator(mode="after")
    def _production_is_strict(self) -> Self:
        if self.env == "production":
            if not self.cookie_secure:
                raise ValueError("SCL_COOKIE_SECURE must be true in production")
            if not self.allowed_origins or any(
                not o.startswith("https://") for o in self.allowed_origins
            ):
                raise ValueError("SCL_WEB_ORIGINS must list only https:// origins in production")
            if len(self.proxy_secret.get_secret_value()) < 32:
                raise ValueError("SCL_PROXY_SECRET needs 32 characters or more in production")
            encrypted = ("require", "verify-ca", "verify-full")
            if make_url(self.database_url).query.get("sslmode") not in encrypted:
                raise ValueError("SCL_DATABASE_URL must end in ?sslmode=require in production")
        return self


@lru_cache
def get_settings() -> Settings:
    return Settings()  # database_url comes from the environment
