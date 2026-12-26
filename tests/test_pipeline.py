"""End-to-end handler tests: only AWS is faked, the drawing code really runs."""
import io
import json
from unittest.mock import MagicMock, patch

import pytest
from PIL import Image

from src import lambda_function as lf

LABELS = [{
    "Name": "Dog",
    "Confidence": 99.0,
    "Instances": [{"BoundingBox": {"Left": 0.1, "Top": 0.3, "Width": 0.5, "Height": 0.5}}],
}]


def image_bytes(mode="RGB", fmt="JPEG"):
    buffer = io.BytesIO()
    Image.new(mode, (200, 200), "blue").save(buffer, fmt)
    return buffer.getvalue()


def s3_event(key):
    return {"Records": [{"s3": {"bucket": {"name": "photos"}, "object": {"key": key}}}]}


def run(monkeypatch, key="dog.jpg", body=None, output_bucket=None):
    monkeypatch.setattr(lf, "SNS_TOPIC_ARN", "arn:aws:sns:us-east-2:123456789012:Test")
    monkeypatch.setattr(lf, "BUCKET_OUTPUT", output_bucket)
    aws = MagicMock()
    aws.get_object.side_effect = lambda **_: {"Body": io.BytesIO(body or image_bytes())}
    aws.detect_labels.return_value = {"Labels": LABELS}
    aws.get_caller_identity.return_value = {"Arn": "test"}
    session = MagicMock()
    session.client.return_value = aws
    with patch("src.lambda_function.boto3.Session", return_value=session):
        return lf.lambda_handler(s3_event(key), None), aws


def test_saves_one_image_with_the_box_drawn(monkeypatch):
    result, aws = run(monkeypatch)

    assert result == {"statusCode": 200, "message": "Success", "labels_detected": 1}
    aws.publish.assert_not_called()

    images = [c.kwargs for c in aws.put_object.call_args_list if c.kwargs["Key"].endswith(".jpg")]
    assert len(images) == 1
    assert images[0]["Bucket"] == "photos"
    assert images[0]["Key"].startswith("annotated/")
    red, green, blue = Image.open(io.BytesIO(images[0]["Body"])).getpixel((20, 120))
    assert red > 150 and blue < 120  # left edge of the red box, on a blue photo


def test_saves_label_metadata_next_to_the_image(monkeypatch):
    _, aws = run(monkeypatch, output_bucket="results")

    saved = {c.kwargs["Key"].rsplit(".", 1)[1]: c.kwargs for c in aws.put_object.call_args_list}
    assert saved["json"]["Bucket"] == saved["jpg"]["Bucket"] == "results"
    assert json.loads(saved["json"]["Body"]) == {"source": "s3://photos/dog.jpg", "labels": LABELS}


def test_transparent_png_is_supported(monkeypatch):
    result, _ = run(monkeypatch, key="logo.png", body=image_bytes("RGBA", "PNG"))
    assert result["statusCode"] == 200


def test_encoded_file_names_are_decoded(monkeypatch):
    _, aws = run(monkeypatch, key="my+dog%281%29.jpg")
    assert aws.get_object.call_args.kwargs["Key"] == "my dog(1).jpg"


def test_own_output_is_skipped(monkeypatch):
    result, aws = run(monkeypatch, key="annotated/dog.jpg")
    assert result["statusCode"] == 200
    aws.detect_labels.assert_not_called()


def test_unreadable_image_sends_an_alert(monkeypatch):
    result, aws = run(monkeypatch, body=b"not an image")
    assert result["statusCode"] == 500
    aws.publish.assert_called_once()


@pytest.mark.parametrize("name", ["lambda_function", "src.lambda_function"])
def test_deploy_package_imports(name, tmp_path):
    """Build the same layout as the deploy job and import the handler from it."""
    import shutil
    import subprocess
    import sys
    from pathlib import Path

    root = Path(__file__).resolve().parent.parent
    shutil.copytree(root / "src", tmp_path / "src")
    shutil.copy(root / "lambda_function.py", tmp_path)
    code = f"import importlib; assert importlib.import_module('{name}').lambda_handler"
    done = subprocess.run([sys.executable, "-c", code], cwd=tmp_path, capture_output=True, text=True)
    assert done.returncode == 0, done.stderr
