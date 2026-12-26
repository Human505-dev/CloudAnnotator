from PIL import Image, ImageDraw
from src import annotation
import io


# -----------------------------
# Test draw_label_text
# -----------------------------
def test_draw_label_text_runs():
    img = Image.new("RGB", (200, 200), color="white")
    draw = ImageDraw.Draw(img)

    # Just ensure it runs without error
    annotation.draw_label_text(
        draw,
        text="Hello 99%",
        position=(10, 50),
        bbox_width=100,
        bbox_height=50,
        img_height=200
    )


def make_photo():
    buffer = io.BytesIO()
    Image.new("RGB", (100, 100), color="blue").save(buffer, format="JPEG")
    return buffer.getvalue()


def label(confidence):
    box = {"Left": 0, "Top": 0, "Width": 1, "Height": 1}
    return [{"Name": "TestObj", "Confidence": confidence, "Instances": [{"BoundingBox": box}]}]


def test_draw_bounding_boxes_draws():
    red, _, blue = annotation.draw_bounding_boxes(make_photo(), label(90.0), 50.0).getpixel((0, 50))
    assert red > 200 and blue < 50


def test_draw_bounding_boxes_ignores_low_confidence():
    red, _, blue = annotation.draw_bounding_boxes(make_photo(), label(40.0), 50.0).getpixel((0, 50))
    assert red < 50 and blue > 200
