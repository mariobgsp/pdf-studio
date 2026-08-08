from pypdf import PdfReader

from app.tools.rotate import SPEC


def test_rotate_90(tmp_path, sample_pdf):
    out = SPEC.handler([sample_pdf], {"angle": "90"}, tmp_path)
    reader = PdfReader(str(out[0]))
    assert len(reader.pages) == 3
    assert all(p.rotation == 90 for p in reader.pages)


def test_rotate_180(tmp_path, sample_pdf):
    out = SPEC.handler([sample_pdf], {"angle": "180"}, tmp_path)
    assert all(p.rotation == 180 for p in PdfReader(str(out[0])).pages)


def test_rotate_rejects_bad_angle(tmp_path, sample_pdf):
    import pytest
    from app.tools import ToolError

    with pytest.raises(ToolError):
        SPEC.handler([sample_pdf], {"angle": "45"}, tmp_path)


def test_rotate_rejects_non_numeric_angle(tmp_path, sample_pdf):
    import pytest
    from app.tools import ToolError

    with pytest.raises(ToolError):
        SPEC.handler([sample_pdf], {"angle": "abc"}, tmp_path)


def test_rotate_spec_metadata():
    assert SPEC.id == "rotate"
    assert SPEC.multiple is False
    assert SPEC.options[0].name == "angle"
    assert SPEC.options[0].values == ("90", "180", "270")
