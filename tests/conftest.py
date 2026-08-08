import pytest
from pathlib import Path

from fastapi.testclient import TestClient
from pypdf import PdfReader, PdfWriter
from reportlab.pdfgen import canvas


def make_pdf(path: Path, pages: int = 1) -> Path:
    c = canvas.Canvas(str(path))
    for i in range(pages):
        c.drawString(72, 720, f"Page {i + 1}")
        c.showPage()
    c.save()
    return path


@pytest.fixture
def client(tmp_path):
    from app.main import create_app

    app = create_app(tmp_path)
    with TestClient(app) as c:
        yield c


@pytest.fixture
def sample_pdf(tmp_path) -> Path:
    return make_pdf(tmp_path / "sample.pdf", 3)


@pytest.fixture
def sample_pdf_2(tmp_path) -> Path:
    return make_pdf(tmp_path / "sample2.pdf", 2)


@pytest.fixture
def protected_pdf(tmp_path) -> Path:
    src = make_pdf(tmp_path / "src.pdf", 2)
    writer = PdfWriter()
    reader = PdfReader(str(src))
    for page in reader.pages:
        writer.add_page(page)
    with open(tmp_path / "protected.pdf", "wb") as fh:
        writer.encrypt("secret")
        writer.write(fh)
    return tmp_path / "protected.pdf"
