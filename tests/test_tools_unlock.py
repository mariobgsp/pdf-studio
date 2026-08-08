from pypdf import PdfReader

from app.tools.unlock import SPEC


def test_unlock_with_password(tmp_path, protected_pdf):
    out = SPEC.handler([protected_pdf], {"password": "secret"}, tmp_path)
    reader = PdfReader(str(out[0]))
    assert reader.is_encrypted is False
    assert len(reader.pages) == 2


def test_unlock_wrong_password(tmp_path, protected_pdf):
    import pytest
    from app.tools import ToolError

    with pytest.raises(ToolError) as excinfo:
        SPEC.handler([protected_pdf], {"password": "wrong"}, tmp_path)
    assert excinfo.value.status == 422


def test_unlock_unencrypted_pdf_passes_through(tmp_path, sample_pdf):
    out = SPEC.handler([sample_pdf], {"password": ""}, tmp_path)
    assert len(PdfReader(str(out[0])).pages) == 3
