from datetime import timedelta
from minio import Minio
from minio.error import S3Error
from ..config import settings

_client: Minio | None = None


def get_minio_client() -> Minio:
    global _client
    if _client is None:
        _client = Minio(
            f"{settings.MINIO_ENDPOINT}:{settings.MINIO_PORT}",
            access_key=settings.MINIO_ACCESS_KEY,
            secret_key=settings.MINIO_SECRET_KEY,
            secure=settings.MINIO_USE_SSL,
        )
    return _client


def ensure_bucket() -> None:
    client = get_minio_client()
    try:
        if not client.bucket_exists(settings.MINIO_BUCKET):
            client.make_bucket(settings.MINIO_BUCKET)
    except S3Error:
        pass


def upload_photo(object_name: str, data: bytes, content_type: str = "image/jpeg") -> str:
    import io
    client = get_minio_client()
    client.put_object(
        settings.MINIO_BUCKET,
        object_name,
        io.BytesIO(data),
        length=len(data),
        content_type=content_type,
    )
    return f"{settings.MINIO_BUCKET}/{object_name}"


def get_presigned_url(photo_uri: str) -> str:
    client = get_minio_client()
    # photo_uri format: "checkins/{studentId}/{sessionId}.jpg"
    # strip bucket prefix if present
    if photo_uri.startswith(f"{settings.MINIO_BUCKET}/"):
        object_name = photo_uri[len(settings.MINIO_BUCKET) + 1:]
    else:
        object_name = photo_uri
    return client.presigned_get_object(
        settings.MINIO_BUCKET, object_name, expires=timedelta(hours=1)
    )
