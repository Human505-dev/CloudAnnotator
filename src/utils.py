import logging
import os
import time

logger = logging.getLogger()
logger.setLevel(logging.INFO)

OUTPUT_PREFIX = "annotated/"


def output_key(key, extension):
    """photos/dog.png -> annotated/dog.png.jpg (keeping the full name stops dog.png and dog.jpg colliding)"""
    return f"{OUTPUT_PREFIX}{os.path.basename(key)}.{extension}"


def retry(func, retries=2, delay=2):
    for attempt in range(1, retries + 1):
        try:
            return func()
        except Exception as e:
            if attempt < retries:
                logger.warning(f"Attempt {attempt} failed: {e}, retrying in {delay}s...")
                time.sleep(delay)
            else:
                raise


def sns_publish(session, topic_arn, subject, message):
    def publish():
        sns = session.client("sns")
        sns.publish(TopicArn=topic_arn, Subject=subject, Message=message)
    retry(publish)


def validate_aws_identity(session):
    sts = session.client("sts")
    identity = sts.get_caller_identity()
    logger.info(f"Running as AWS identity: {identity['Arn']}")
    return identity
