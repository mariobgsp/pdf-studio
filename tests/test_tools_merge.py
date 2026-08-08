from pypdf import PdfReader

from app.tools.merge import SPEC


def test_merge_two_pdfs_in_order(tmp_path, sample_pdf, sample_pdf_2):
    out = SPEC.handler([sample_pdf, sample_pdf_2], {}, tmp_path)
    assert len(out) == 1
    assert len(PdfReader(str(out[0])).pages) == 5


def test_merge_single_pdf(tmp_path, sample_pdf):
    out = SPEC.handler([sample_pdf], {}, tmp_path)
    assert len(out) == 1
    assert len(PdfReader(str(out[0])).pages) == 3


def test_merge_spec_metadata():
    assert SPEC.id == "merge"
    assert SPEC.multiple is True
    assert SPEC.accepts == ("pdf",)
