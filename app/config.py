from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    PORT: int = 3000
    JWT_SECRET: str = "change_me_in_production"
    JWT_EXPIRES_IN: str = "30d"

    DATABASE_URL: str = "postgresql+asyncpg://postgres:postgres@localhost:5432/campusquest"

    MINIO_ENDPOINT: str = "localhost"
    MINIO_PORT: int = 9000
    MINIO_USE_SSL: bool = False
    MINIO_ACCESS_KEY: str = "minioadmin"
    MINIO_SECRET_KEY: str = "minioadmin"
    MINIO_BUCKET: str = "checkins"

    FIREBASE_CREDENTIALS_PATH: str = "campus-quest-8b233.json"
    FIREBASE_CREDENTIALS_JSON: str = ""

    model_config = {"env_file": ".env", "extra": "ignore"}


settings = Settings()
