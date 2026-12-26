import io

from PIL import Image, ImageDraw, ImageFont


def draw_label_text(draw, text, position, bbox_width, bbox_height, img_height, fill='white', bg='red'):
    x, y = position
    font_path = "/opt/fonts/DejaVuSans-Bold.ttf"

    def measure(size):
        try:
            font = ImageFont.truetype(font_path, size)
        except Exception:
            font = ImageFont.load_default(size)
        left, top, right, bottom = draw.textbbox((0, 0), text, font=font)
        return font, right - left, bottom - top

    font_size = max(int(bbox_height * 0.5), int(img_height * 0.03), 12)
    font, text_width, text_height = measure(font_size)
    while text_width > bbox_width and font_size > 6:
        font_size -= 1
        font, text_width, text_height = measure(font_size)

    padding = 2
    rect_x0 = x
    rect_y0 = max(y - text_height - padding*2, 0)
    rect_x1 = x + text_width + padding*2
    rect_y1 = max(y, rect_y0 + text_height + padding*2)
    draw.rectangle([rect_x0, rect_y0, rect_x1, rect_y1], fill=bg)

    # Anchor at the top of the letters so the text sits inside the background
    draw.text((rect_x0 + padding, rect_y0 + padding), text, fill=fill, font=font, anchor="lt")


def draw_bounding_boxes(photo, labels, min_confidence=70.0):
    """Return the photo (bytes) as an image with a labeled box around every detected object."""
    image = Image.open(io.BytesIO(photo)).convert("RGB")  # JPEG output has no transparency
    img_width, img_height = image.size
    draw = ImageDraw.Draw(image)

    for label in labels:
        for instance in label.get('Instances', []):
            confidence = instance.get('Confidence', label.get('Confidence', 0.0))
            if confidence < min_confidence:
                continue

            box = instance['BoundingBox']
            left = img_width * box['Left']
            top = img_height * box['Top']
            width = img_width * box['Width']
            height = img_height * box['Height']

            draw.rectangle([left, top, left+width, top+height], outline='red', width=3)
            text_combined = f"{label['Name']} {confidence:.1f}%"
            draw_label_text(draw, text_combined, (left, top), width, height, img_height)

    return image
