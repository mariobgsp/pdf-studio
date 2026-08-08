# pdf-studio

Local ilovePDF-style PDF tools. Everything runs on your machine — files never leave your computer.

## Tools

Merge · Split · Compress · Rotate · Unlock · JPG to PDF · PDF to JPG · Word to PDF · PDF to Word

## Install

Requires Python 3.10+. Word to PDF additionally requires [LibreOffice](https://www.libreoffice.org)
(Windows / macOS / Linux).

```bash
python -m venv .venv
.venv/bin/pip install -e .
```

## Run

```bash
.venv/bin/uvicorn app.main:app --reload
```

Open http://127.0.0.1:8000

## Tests

```bash
.venv/bin/pip install -e ".[dev]"
.venv/bin/pytest
```

## Notes

- Uploaded files and results are stored under `data/` and deleted after 1 hour.
- PDF → Word uses pdf2docx; Word → PDF uses LibreOffice headless.
