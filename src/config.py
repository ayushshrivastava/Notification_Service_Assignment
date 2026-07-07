from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    database_url: str
    redis_host: str
    redis_port: str

    # This tells Pydantic to read from a .env file
    model_config = SettingsConfigDict(env_file=".env")


settings = Settings()
