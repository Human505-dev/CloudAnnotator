import io
import json
import os
from urllib.parse import unquote_plus

import boto3

from .annotation import draw_bounding_boxes
from .rekognition_client import detect_labels
from .utils import output_key, retry, sns_publish, validate_aws_identity, OUTPUT_PREFIX

# Environment variables
BUCKET_OUTPUT = os.environ.get("ANNOTATED_BUCKET")  # defaults to the bucket the photo came from
SNS_TOPIC_ARN = os.environ.get("SNS_TOPIC_ARN")
CONFIDENCE_THRESHOLD = float(os.environ.get("CONFIDENCE_THRESHOLD", 70.0))
MAX_LABELS = int(os.environ.get("MAX_LABELS", 10))


def lambda_handler(event, context):
    if not SNS_TOPIC_ARN:
        raise RuntimeError("SNS_TOPIC_ARN environment variable is required")

    record = event["Records"][0]
    bucket = record["s3"]["bucket"]["name"]
    key = unquote_plus(record["s3"]["object"]["key"])  # S3 events URL-encode the key

    # Saving into the source bucket triggers this function again: ignore our own output
    if key.startswith(OUTPUT_PREFIX):
        return {"statusCode": 200, "message": "Skipped annotated image"}

    session = boto3.Session()
    validate_aws_identity(session)

    # Detect labels
    try:
        labels = detect_labels(bucket, key, session, MAX_LABELS, CONFIDENCE_THRESHOLD)
    except Exception as e:
        sns_publish(session, SNS_TOPIC_ARN, "Rekognition Error", f"Error detecting labels: {e}")
        return {"statusCode": 500, "error": str(e)}

    # Handle no labels
    if not labels:
        sns_publish(session, SNS_TOPIC_ARN, "Empty Results", f"No labels detected in image {key}")
        return {"statusCode": 200, "message": "No labels detected"}

    # Draw the boxes, then save the image and its labels
    try:
        s3 = session.client("s3")
        photo = retry(lambda: s3.get_object(Bucket=bucket, Key=key)["Body"].read())
        image = draw_bounding_boxes(photo, labels, CONFIDENCE_THRESHOLD)
        buffer = io.BytesIO()
        image.save(buffer, format="JPEG")

        target = BUCKET_OUTPUT or bucket
        metadata = json.dumps({"source": f"s3://{bucket}/{key}", "labels": labels})
        retry(lambda: s3.put_object(
            Bucket=target, Key=output_key(key, "jpg"), Body=buffer.getvalue(), ContentType="image/jpeg"))
        retry(lambda: s3.put_object(
            Bucket=target, Key=output_key(key, "json"), Body=metadata, ContentType="application/json"))
    except Exception as e:
        sns_publish(session, SNS_TOPIC_ARN, "Annotation Error", f"Error annotating image {key}: {e}")
        return {"statusCode": 500, "error": str(e)}

    return {"statusCode": 200, "message": "Success", "labels_detected": len(labels)}
