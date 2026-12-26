"""Lambda entry point: lets the default handler, lambda_function.lambda_handler, load the src package."""
from src.lambda_function import lambda_handler  # noqa: F401
