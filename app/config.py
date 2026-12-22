from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_name: str = "Universal Shop"
    debug: bool = True

    database_url: str
    secret_key: str

    stripe_secret_key: str = ""
    stripe_webhook_secret: str = ""

    upload_dir: str = "uploads"

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )


settings = Settings()  # type: ignore[call-arg]
