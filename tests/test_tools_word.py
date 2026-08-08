import pytest
from docx import Document
from pypdf import PdfReader

from app.tools import ToolError
from app.tools.pdf_to_word import SPEC as PDF_TO_WORD
from app.tools.word_to_pdf import SPEC as WORD_TO_PDF


def make_docx(path) -> None:
    doc = Document()
    doc.add_paragraph("Hello from pdf-studio")
    doc.save(str(path))


def test_pdf_to_word(tmp_path, sample_pdf):
    out = PDF_TO_WORD.handler([sample_pdf], {}, tmp_path)
    assert out[0].suffix == ".docx"
    text = "\n".join(p.text for p in Document(str(out[0])).paragraphs)
    assert "Page 1" in text


def test_word_to_pdf_requires_soffice(tmp_path, monkeypatch):
    if not pytest.importorskip("app.soffice").find_soffice():
        monkeypatch.setattr("app.soffice.find_soffice", lambda: None)
        monkeypatch.setattr("app.tools.word_to_pdf.find_soffice", lambda: None)
        with pytest.raises(ToolError) as excinfo:
            WORD_TO_PDF.handler([make_docx(tmp_path / "doc.docx") and tmp_path / "doc.docx"], {}, tmp_path)
        assert excinfo.value.status == 503
    else:
        doc = tmp_path / "doc.docx"
        make_docx(doc)
        out = WORD_TO_PDF.handler([doc], {}, tmp_path)
        assert len(PdfReader(str(out[0])).pages) >= 1


def test_word_to_pdf_converts(tmp_path):
    pytest.importorskip("app.soffice")
    from app.soffice import find_soffice

    if find_soffice() is None:
        pytest.skip("LibreOffice not installed")
    doc = tmp_path / "doc.docx"
    make_docx(doc)
    out = WORD_TO_PDF.handler([doc], {}, tmp_path)
    assert out[0].suffix == ".pdf"
    assert len(PdfReader(str(out[0])).pages) >= 1
