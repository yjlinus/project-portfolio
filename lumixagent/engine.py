"""LumixAgent image tools. Every operation returns a new image."""
from __future__ import annotations

import json
import math
from io import BytesIO
from pathlib import Path

from PIL import Image, ImageEnhance, ImageFilter, ImageOps

TOOLS = json.loads(Path(__file__).with_name("tools.json").read_text(encoding="utf-8"))
SCHEMAS = {t["name"]: t["parameters"]["properties"] for t in TOOLS}
MAX_STEPS = 4
MAX_PIXELS = 25_000_000
MAX_BYTES = 30 * 1024 * 1024
BOUNDS = {
    "adjust_brightness": (0.3, 2), "adjust_contrast": (0.5, 2),
    "adjust_saturation": (0, 2), "sharpen_photo": (0.5, 3),
    "blur_photo": (1, 15), "add_border": (2, 100), "resize_to_fit": (256, 2048),
}
RATIOS = {
    "instagram_square": (1, 1), "profile_square": (1, 1),
    "portrait_4_5": (4, 5), "story_9_16": (9, 16), "landscape_16_9": (16, 9),
}
COLORS = {"white": "white", "black": "black", "gold": "#d4af37",
          "blue": "#2878b5", "red": "#b53030"}
ENHANCERS = {
    "adjust_brightness": ImageEnhance.Brightness,
    "adjust_contrast": ImageEnhance.Contrast,
    "adjust_saturation": ImageEnhance.Color,
    "sharpen_photo": ImageEnhance.Sharpness,
}


class EditError(ValueError):
    """A validation message suitable for displaying directly to the user."""


def check_size(width, height):
    if min(width, height) < 1 or width * height > MAX_PIXELS:
        raise EditError("Choose a non-empty image of up to 25 megapixels.")


def read_photo(source):
    """Accept an in-memory file or a Pillow image. Ignore untrusted filenames."""
    def normalize(im):
        check_size(*im.size)
        if getattr(im, "is_animated", False):
            raise EditError("Choose a still photo instead of an animation.")
        rgb = ImageOps.exif_transpose(im).convert("RGB")
        rgb.info.clear()
        return rgb

    try:
        if isinstance(source, Image.Image):
            return normalize(source)
        if not isinstance(source, (bytes, bytearray, memoryview)) or not source:
            raise EditError("Choose a JPG, PNG or WebP photo.")
        if len(source) > MAX_BYTES:
            raise EditError("Choose a file up to 30 MiB.")
        with Image.open(BytesIO(source), formats=("JPEG", "PNG", "WEBP")) as im:
            return normalize(im)
    except EditError:
        raise
    except (OSError, ValueError, SyntaxError, Image.DecompressionBombError) as err:
        raise EditError("Cannot read that file. Try a valid JPG, PNG or WebP photo.") from err


def png_bytes(image):
    if image is None:
        raise EditError("Upload a photo first.")
    buffer = BytesIO()
    image.save(buffer, format="PNG")
    return buffer.getvalue()


def validate(name, args):
    """Use the same argument schema for local commands and Gemini requests."""
    if not isinstance(name, str) or name not in SCHEMAS:
        raise EditError("Unknown editing tool. No changes were made.")
    props = SCHEMAS[name]
    if not isinstance(args, dict) or set(args) != set(props):
        raise EditError(f"Check the arguments for {name}.")
    clean = {}
    for key, spec in props.items():
        value = args[key]
        kind = spec["type"]
        if kind == "string":
            if not isinstance(value, str):
                raise EditError(f"Invalid {key}.")
        else:
            if type(value) not in (int, float) or (type(value) is float and not math.isfinite(value)):
                raise EditError(f"Use a finite number for {key}.")
            if kind == "integer":
                if value != int(value):
                    raise EditError(f"Use a whole number for {key}.")
                value = int(value)
            if name in BOUNDS:
                lo, hi = BOUNDS[name]
                if not lo <= value <= hi:
                    raise EditError(f"{key} must be between {lo} and {hi}.")
        if "enum" in spec and value not in spec["enum"]:
            raise EditError(f"Choose {key} from " + ", ".join(map(str, spec["enum"])) + ".")
        clean[key] = value
    return clean


def _crop(image, ratio):
    w, h = image.size
    a, b = ratio
    new_w, new_h = min(w, max(1, h * a // b)), min(h, max(1, w * b // a))
    x, y = (w - new_w) // 2, (h - new_h) // 2
    return image.crop((x, y, x + new_w, y + new_h))


def _filter(image, filter_name):
    if filter_name == "warm":
        image = ImageEnhance.Color(image).enhance(1.08)
        r, g, b = image.split()
        image = Image.merge("RGB", (ImageEnhance.Brightness(r).enhance(1.04), g, ImageEnhance.Brightness(b).enhance(0.90)))
    elif filter_name == "vintage":
        image = ImageOps.colorize(ImageOps.grayscale(image), black="#30251f", white="#e8cf9f").convert("RGB")
        image = ImageEnhance.Contrast(image).enhance(0.92)
    elif filter_name == "cinematic":
        image = ImageEnhance.Contrast(image).enhance(1.18)
        image = ImageEnhance.Color(image).enhance(0.82)
    elif filter_name == "vivid":
        image = ImageEnhance.Color(image).enhance(1.35)
        image = ImageEnhance.Contrast(image).enhance(1.08)
        image = ImageEnhance.Sharpness(image).enhance(1.15)
    elif filter_name == "cool":
        r, g, b = image.split()
        image = Image.merge("RGB", (ImageEnhance.Brightness(r).enhance(0.92), g, ImageEnhance.Brightness(b).enhance(1.10)))
    elif filter_name == "sepia":
        gray = ImageOps.grayscale(image)
        image = ImageOps.colorize(gray, black="#38291e", white="#f4dfb7").convert("RGB")
    elif filter_name == "soft":
        image = image.filter(ImageFilter.GaussianBlur(radius=0.7))
        image = ImageEnhance.Contrast(image).enhance(0.94)
        image = ImageEnhance.Color(image).enhance(0.93)
    return image


def apply_tool(image, name, args):
    if image is None:
        raise EditError("Upload a photo first.")
    args = validate(name, args)
    if name in ENHANCERS:
        return ENHANCERS[name](image).enhance(args["factor"])
    if name == "convert_to_grayscale":
        return ImageOps.grayscale(image).convert("RGB")
    if name == "blur_photo":
        return image.filter(ImageFilter.GaussianBlur(radius=args["radius"]))
    if name == "crop_to_square":
        return _crop(image, (1, 1))
    if name == "crop_for_social":
        return _crop(image, RATIOS[args["format_name"]])
    if name == "rotate_photo":
        return image.rotate(-args["degrees"], expand=True)
    if name == "flip_photo":
        return ImageOps.flip(image) if args["direction"] == "vertical" else ImageOps.mirror(image)
    if name == "apply_filter":
        return _filter(image, args["filter_name"])
    if name == "auto_enhance":
        output = ImageOps.autocontrast(image, cutoff=1)
        output = ImageEnhance.Color(output).enhance(1.08)
        output = ImageEnhance.Contrast(output).enhance(1.06)
        return ImageEnhance.Sharpness(output).enhance(1.12)
    if name == "add_border":
        size = args["size"]
        check_size(image.width + 2 * size, image.height + 2 * size)
        return ImageOps.expand(image, border=size, fill=COLORS[args["color"]])
    if name == "resize_to_fit":
        result = image.copy()
        result.thumbnail((args["max_side"],) * 2, Image.Resampling.LANCZOS)
        return result
    raise EditError("Tool has no implementation.")


# Commands use the same parameter order as the corresponding function schema.
COMMANDS = {
    "square": "crop_to_square", "rotate": "rotate_photo", "grayscale": "convert_to_grayscale",
    "brightness": "adjust_brightness", "contrast": "adjust_contrast",
    "saturation": "adjust_saturation", "sharpen": "sharpen_photo",
    "blur": "blur_photo", "crop": "crop_for_social", "flip": "flip_photo",
    "filter": "apply_filter", "enhance": "auto_enhance", "border": "add_border",
    "resize": "resize_to_fit",
}


def parse_command(text):
    words = text.strip().lower().split()
    if not words:
        raise EditError("Add a command between separators.")
    token, params = words[0], words[1:]
    if token == "vivid" and not params:
        return "apply_filter", {"filter_name": "vivid"}
    if token == "rotate" and not params:
        params = ["90"]
    name = COMMANDS.get(token)
    if not name:
        raise EditError("Unknown command. Try square, rotate, vivid or grayscale.")
    schema = SCHEMAS[name]
    if len(params) != len(schema):
        raise EditError("Try " + " ".join([token, *schema]) + ".")
    args = {}
    for (key, spec), value in zip(schema.items(), params):
        try:
            args[key] = value if spec["type"] == "string" else float(value)
        except ValueError:
            raise EditError(f"Use a number for {key}.") from None
    return name, validate(name, args)
