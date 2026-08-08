from pypdf import PdfReader

from app.tools.split import SPEC


def test_split_all_pages(tmp_path, sample_pdf):
    out = SPEC.handler([sample_pdf], {"mode": "all"}, tmp_path)
    assert len(out) == 3
    assert all(len(PdfReader(str(p)).pages) == 1 for p in out)


def test_split_range(tmp_path, sample_pdf):
    out = SPEC.handler([sample_pdf], {"mode": "range", "range": "2-3"}, tmp_path)
    assert len(out) == 1
    assert len(PdfReader(str(out[0])).pages) == 2


def test_split_single_page_notation(tmp_path, sample_pdf):
    out = SPEC.handler([sample_pdf], {"mode": "range", "range": "2"}, tmp_path)
    assert len(PdfReader(str(out[0])).pages) == 1


def test_split_invalid_range(tmp_path, sample_pdf):
    import pytest
    from app.tools import ToolError

    with pytest.raises(ToolError):
        SPEC.handler([sample_pdf], {"mode": "range", "range": "2-9"}, tmp_path)


def test_split_range_missing_required(tmp_path, sample_pdf):
    import pytest
    from app.tools import ToolError

    with pytest.raises(ToolError):
        SPEC.handler([sample_pdf], {"mode": "range"}, tmp_path)
