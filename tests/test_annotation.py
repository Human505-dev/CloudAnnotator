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


def test_label_text_scales_with_the_photo():
    def label_height(size):
        img = Image.new("RGB", (size, size), "white")
        annotation.draw_label_text(ImageDraw.Draw(img), "Dog", (0, size - 1), size, size // 4, size)
        return sum(img.getpixel((0, y)) == (255, 0, 0) for y in range(size))

    assert label_height(1600) > 3 * label_height(200)


def test_label_background_shrinks_with_the_text():
    img = Image.new("RGB", (400, 1000), "white")
    annotation.draw_label_text(ImageDraw.Draw(img), "A long label 98.0%", (0, 900), 200, 800, 1000)
    background = sum(img.getpixel((1, y)) == (255, 0, 0) for y in range(1000))
    assert 10 < background < 40


def test_label_at_the_top_edge_stays_visible():
    img = Image.new("RGB", (400, 400), "white")
    annotation.draw_label_text(ImageDraw.Draw(img), "Dog", (0, -2), 200, 100, 400)
    assert img.getpixel((1, 5)) == (255, 0, 0)
