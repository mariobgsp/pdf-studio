from pypdf import PdfReader

from app.tools.compress import SPEC


def test_compress_medium(tmp_path, sample_pdf):
    out = SPEC.handler([sample_pdf], {"level": "medium"}, tmp_path)
    assert len(out) == 1
    assert len(PdfReader(str(out[0])).pages) == 3
    assert out[0].stat().st_size <= sample_pdf.stat().st_size + 4096


def test_compress_high(tmp_path, sample_pdf):
    out = SPEC.handler([sample_pdf], {"level": "high"}, tmp_path)
    assert len(PdfReader(str(out[0])).pages) == 3


def test_compress_low(tmp_path, sample_pdf):
    out = SPEC.handler([sample_pdf], {"level": "low"}, tmp_path)
    assert len(out) == 1
    assert len(PdfReader(str(out[0])).pages) == 3


def test_compress_high_recompresses_uncompressed_streams(tmp_path, sample_pdf):
    import pikepdf

    uncompressed = tmp_path / "uncompressed.pdf"
    src = pikepdf.open(str(sample_pdf))
    src.save(
        str(uncompressed),
        compress_streams=False,
        object_stream_mode=pikepdf.ObjectStreamMode.disable,
    )
    src.close()
    out = SPEC.handler([uncompressed], {"level": "high"}, tmp_path)
    assert out[0].stat().st_size < uncompressed.stat().st_size


def test_compress_rejects_bad_level(tmp_path, sample_pdf):
    import pytest
    from app.tools import ToolError

    with pytest.raises(ToolError):
        SPEC.handler([sample_pdf], {"level": "extreme"}, tmp_path)
