# image_optimizer.py

from PIL import Image


def optimize_image(input_path, output_path, max_width=1024, quality=70):
    img = Image.open(input_path)

    if img.mode in ("RGBA", "P"):
        img = img.convert("RGB")

    width, height = img.size

    if width > max_width:
        ratio = max_width / width
        new_height = int(height * ratio)
        img = img.resize((max_width, new_height))

    img.save(
        output_path,
        "JPEG",
        quality=quality,
        optimize=True
    )

    return output_path