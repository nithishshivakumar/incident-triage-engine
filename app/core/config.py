from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    database_url: str = "postgresql://triage_user:triage_password@localhost:5432/triage_db"


settings = Settings()