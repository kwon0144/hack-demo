import os

import boto3

s3 = boto3.client("s3")
dynamodb = boto3.client("dynamodb")
kms = boto3.client("kms")

SOURCE_BUCKET = os.environ["SOURCE_BUCKET"]
THUMBNAIL_BUCKET = os.environ["THUMBNAIL_BUCKET"]
METADATA_TABLE = os.environ["METADATA_TABLE"]
KMS_KEY_ID = os.environ["KMS_KEY_ID"]


def _resize(body: bytes) -> bytes:
    return body[:1024]


def handler(event, context):
    processed = 0

    for record in event["Records"]:
        source_key = record["s3"]["object"]["key"]

        obj = s3.get_object(Bucket=SOURCE_BUCKET, Key=source_key)
        image_data = obj["Body"].read()

        thumbnail_data = _resize(image_data)

        kms.generate_data_key(KeyId=KMS_KEY_ID, KeySpec="AES_256")

        thumbnail_key = f"thumbs/{source_key}"
        s3.put_object(
            Bucket=THUMBNAIL_BUCKET,
            Key=thumbnail_key,
            Body=thumbnail_data,
            ServerSideEncryption="aws:kms",
            SSEKMSKeyId=KMS_KEY_ID,
        )

        dynamodb.put_item(
            TableName=METADATA_TABLE,
            Item={
                "source_key": {"S": source_key},
                "thumbnail_key": {"S": thumbnail_key},
                "source_size": {"N": str(len(image_data))},
                "thumbnail_size": {"N": str(len(thumbnail_data))},
            },
        )

        processed += 1

    return {"processed": processed}
