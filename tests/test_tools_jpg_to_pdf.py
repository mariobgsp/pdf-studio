from pathlib import Path

from PIL import Image
from pypdf import PdfReader

from app.tools.jpg_to_pdf import SPEC


def make_jpg(path: Path, color=(255, 0, 0)) -> Path:
    Image.new("RGB", (100, 80), color).save(path)
    return path


def test_two_images_to_pdf(tmp_path):
    files = [make_jpg(tmp_path / "a.jpg"), make_jpg(tmp_path / "b.png", (0, 255, 0))]
    out = SPEC.handler(files, {}, tmp_path)
    assert len(out) == 1
    assert len(PdfReader(str(out[0])).pages) == 2


def test_one_image_to_pdf(tmp_path):
    files = [make_jpg(tmp_path / "a.jpg")]
    out = SPEC.handler(files, {}, tmp_path)
    assert len(PdfReader(str(out[0])).pages) == 1


def test_handles_rgba_png(tmp_path):
    path = tmp_path / "rgba.png"
    Image.new("RGBA", (50, 50), (255, 0, 0, 128)).save(path)
    out = SPEC.handler([path], {}, tmp_path)
    assert len(PdfReader(str(out[0])).pages) == 1


def test_rejects_corrupt_image(tmp_path):
    bad = tmp_path / "bad.jpg"
    bad.write_bytes(b"not an image")
    import pytest
    from app.tools import ToolError

    with pytest.raises(ToolError):
        SPEC.handler([bad], {}, tmp_path)
