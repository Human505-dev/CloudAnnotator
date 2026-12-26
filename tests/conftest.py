import os

# Read when src.lambda_function is imported, so it has to be set before any test module loads
os.environ.setdefault("SNS_TOPIC_ARN", "arn:aws:sns:us-east-1:123456789012:TestTopic")
