from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    PORT: int = 3000
    JWT_SECRET: str = "change_me_in_production"
    JWT_EXPIRES_IN: str = "30d"

    POSTGRES_HOST: str = "localhost"
    POSTGRES_PORT: int = 5432
    POSTGRES_DB: str = "campusquest"
    POSTGRES_USER: str = "postgres"
    POSTGRES_PASSWORD: str = "postgres"

    MINIO_ENDPOINT: str = "localhost"
    MINIO_PORT: int = 9000
    MINIO_USE_SSL: bool = False
    MINIO_ACCESS_KEY: str = "minioadmin"
    MINIO_SECRET_KEY: str = "minioadmin"
    MINIO_BUCKET: str = "checkins"

    FIREBASE_CREDENTIALS_PATH: str = "campus-quest-8b233.json"
    FIREBASE_CREDENTIALS_JSON: str = ""

    @property
    def DATABASE_URL(self) -> str:
        return (
            f"postgresql+asyncpg://{self.POSTGRES_USER}:{self.POSTGRES_PASSWORD}"
            f"@{self.POSTGRES_HOST}:{self.POSTGRES_PORT}/{self.POSTGRES_DB}"
        )

    model_config = {"env_file": ".env"}


settings = Settings()
