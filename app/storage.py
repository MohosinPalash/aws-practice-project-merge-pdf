"""S3 access. Credentials are never written here: boto3 finds them itself
(environment variables locally, the EC2 instance's IAM role on AWS)."""

import boto3
from botocore.config import Config


class S3Storage:
    def __init__(self, bucket: str, region: str, endpoint_url: str | None, url_expiry: int):
        self.bucket = bucket
        self.url_expiry = url_expiry
        self._client = boto3.client(
            "s3",
            region_name=region,
            endpoint_url=endpoint_url,  # None = real AWS. A URL = fake S3 (moto)
            config=Config(
                signature_version="s3v4",
                s3={"addressing_style": "path"},
                connect_timeout=3,
                read_timeout=10,
                retries={"total_max_attempts": 2},
            ),
        )

    def put_pdf(self, key: str, data: bytes) -> None:
        self._client.put_object(
            Bucket=self.bucket,
            Key=key,
            Body=data,
            ContentType="application/pdf",
            ServerSideEncryption="AES256",  # encrypt at rest
        )

    def download_url(self, key: str, filename: str) -> str:
        return self._client.generate_presigned_url(
            "get_object",
            Params={
                "Bucket": self.bucket,
                "Key": key,
                "ResponseContentDisposition": f'attachment; filename="{filename}"',
            },
            ExpiresIn=self.url_expiry,
        )

