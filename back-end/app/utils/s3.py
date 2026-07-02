import boto3
from app.core.config import Settings

settings = Settings()

_s3_client = None


def _get_s3():
    global _s3_client
    if _s3_client is None:
        _s3_client = boto3.client("s3", region_name=settings.aws_region)
    return _s3_client


def upload_file(key: str, data: bytes, content_type: str = "application/octet-stream") -> str | None:
    if not settings.s3_bucket:
        return None
    try:
        _get_s3().put_object(
            Bucket=settings.s3_bucket,
            Key=key,
            Body=data,
            ContentType=content_type,
        )
        if settings.s3_public_base_url:
            return f"{settings.s3_public_base_url.rstrip('/')}/{key}"
        return f"https://{settings.s3_bucket}.s3.{settings.aws_region}.amazonaws.com/{key}"
    except Exception as e:
        print(f"S3 upload error: {e}")
        return None
