"""Pixel comparisons, parameter boundaries and the entire local command set."""
import math
from io import BytesIO

import pytest
from PIL import Image, ImageEnhance, ImageFilter, ImageOps

from engine import (COMMANDS, SCHEMAS, EditError, apply_tool, parse_command,
                    read_photo, validate)


def same(a, b):
    assert a.mode == b.mode and a.size == b.size
    assert a.tobytes() == b.tobytes()


def test_commands_cover_every_registered_tool():
    assert len(SCHEMAS) == 14
    assert set(COMMANDS.values()) == set(SCHEMAS)


@pytest.mark.parametrize("command, expected", [
    ("square", lambda p: p.crop((80, 0, 400, 320))),
    ("  RoTaTe ", lambda p: p.transpose(Image.Transpose.ROTATE_270)),
    ("rotate 180", lambda p: p.transpose(Image.Transpose.ROTATE_180)),
    ("rotate 270", lambda p: p.transpose(Image.Transpose.ROTATE_90)),
    ("grayscale", lambda p: ImageOps.grayscale(p).convert("RGB")),
    ("vivid", lambda p: ImageEnhance.Sharpness(ImageEnhance.Contrast(
        ImageEnhance.Color(p).enhance(1.35)).enhance(1.08)).enhance(1.15)),
    ("flip horizontal", ImageOps.mirror), ("flip vertical", ImageOps.flip),
    ("brightness 1.4", lambda p: ImageEnhance.Brightness(p).enhance(1.4)),
    ("contrast 0.6", lambda p: ImageEnhance.Contrast(p).enhance(0.6)),
    ("saturation 0", lambda p: ImageEnhance.Color(p).enhance(0)),
    ("sharpen 2", lambda p: ImageEnhance.Sharpness(p).enhance(2)),
    ("blur 2", lambda p: p.filter(ImageFilter.GaussianBlur(radius=2))),
    ("border 8 gold", lambda p: ImageOps.expand(p, border=8, fill="#d4af37")),
    ("enhance", lambda p: ImageEnhance.Sharpness(ImageEnhance.Contrast(
        ImageEnhance.Color(ImageOps.autocontrast(p, cutoff=1)).enhance(1.08)
        ).enhance(1.06)).enhance(1.12)),
])
def test_exact_pixels_and_no_input_mutation(command, expected, photo):
    original = photo.copy()
    result = apply_tool(photo, *parse_command(command))
    same(result, expected(original))
    same(photo, original)


@pytest.mark.parametrize("style", ["warm", "vintage", "cinematic", "vivid", "cool", "sepia", "soft"])
def test_filter_changes_pixels_without_changing_size(style, photo):
    result = apply_tool(photo, *parse_command(f"filter {style}"))
    assert result.mode == "RGB" and result.size == photo.size
    assert result.tobytes() != photo.tobytes()


@pytest.mark.parametrize("preset, box", [
    ("instagram_square", (80, 0, 400, 320)), ("profile_square", (80, 0, 400, 320)),
    ("portrait_4_5", (112, 0, 368, 320)), ("story_9_16", (150, 0, 330, 320)),
    ("landscape_16_9", (0, 25, 480, 295)),
])
def test_social_crop_is_centered(preset, box, photo):
    same(apply_tool(photo, *parse_command("crop " + preset)), photo.crop(box))


def test_resize_preserves_aspect_and_never_enlarges(photo):
    assert apply_tool(photo, *parse_command("resize 300")).size == (300, 200)
    same(apply_tool(photo, *parse_command("resize 2048")), photo)


@pytest.mark.parametrize("text", [
    "rotate 45", "rotate -90", "rotate 90.5", "blur 0", "blur 16", "brightness 2.01",
    "brightness 0.29", "contrast 0.2", "contrast 2.1", "saturation -2", "saturation 3",
    "sharpen 0", "sharpen 3.1", "border 1 blue", "border 101 blue", "border 5 purple",
    "resize 255", "resize 2049", "crop unknown", "flip up", "filter sunny", "flip",
    "square now", "brightness hello", "contrast nan", "blur inf", "resize -inf", "",
])
def test_invalid_local_parameters_are_rejected(text):
    with pytest.raises(EditError):
        parse_command(text)


@pytest.mark.parametrize("name, args", [
    ("rotate_photo", {"degrees": True}), ("blur_photo", {"radius": math.nan}),
    ("apply_filter", {"filter_name": []}), ("crop_to_square", {"extra": True}),
    ("adjust_brightness", {"factor": "1.1"}), ("add_border", {"size": 20}),
    ("flip_photo", None), ("auto_enhance", []), ("delete_image", {}), ([], {}),
])
def test_model_arguments_are_strict(name, args):
    with pytest.raises(EditError):
        validate(name, args)


@pytest.mark.parametrize("fmt", ["JPEG", "PNG", "WEBP"])
def test_supported_files(photo, fmt):
    buf = BytesIO()
    photo.save(buf, fmt)
    result = read_photo(buf.getvalue())
    assert result.mode == "RGB" and result.size == photo.size


def test_exif_orientation_is_applied_and_metadata_removed(photo):
    buf = BytesIO()
    exif = Image.Exif()
    exif[274] = 6
    photo.save(buf, format="JPEG", exif=exif)
    decoded = read_photo(buf.getvalue())
    assert decoded.size == photo.size[::-1] and not decoded.getexif()


def test_reject_animation(photo):
    buf = BytesIO()
    photo.save(buf, format="PNG", save_all=True, append_images=[ImageOps.mirror(photo)])
    with pytest.raises(EditError, match="still photo"):
        read_photo(buf.getvalue())


def test_size_limits_cover_files_and_edits(monkeypatch, photo):
    monkeypatch.setattr("engine.MAX_BYTES", 3)
    with pytest.raises(EditError, match="MiB"):
        read_photo(b"more than three bytes")
    monkeypatch.setattr("engine.MAX_PIXELS", photo.width * photo.height)
    with pytest.raises(EditError, match="megapixels"):
        apply_tool(photo, *parse_command("border 2 blue"))
