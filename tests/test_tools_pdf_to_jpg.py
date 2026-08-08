import os

from app.tools.pdf_to_jpg import SPEC


def test_all_pages(tmp_path, sample_pdf):
    out = SPEC.handler([sample_pdf], {"dpi": "100"}, tmp_path)
    assert len(out) == 3
    assert all(p.suffix == ".jpg" and p.stat().st_size > 0 for p in out)


def test_range(tmp_path, sample_pdf):
    out = SPEC.handler([sample_pdf], {"mode": "range", "range": "2", "dpi": "100"}, tmp_path)
    assert len(out) == 1
    assert out[0].name == "page_2.jpg"


def test_dpi_affects_file_size(tmp_path, sample_pdf):
    low_dir, high_dir = tmp_path / "low", tmp_path / "high"
    low_dir.mkdir()
    high_dir.mkdir()
    low = SPEC.handler([sample_pdf], {"dpi": "100"}, low_dir)
    high = SPEC.handler([sample_pdf], {"dpi": "300"}, high_dir)
    low_bytes = sum(p.stat().st_size for p in low)
    high_bytes = sum(p.stat().st_size for p in high)
    assert high_bytes > low_bytes
