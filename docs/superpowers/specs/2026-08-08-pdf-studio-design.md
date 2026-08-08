# pdf-studio: Local ilovePDF Clone — Design

**Date:** 2026-08-08
**Status:** Approved

## Purpose

A local, single-user web app that mimics the look and toolset of ilovepdf.com. All PDF processing happens on the user's own machine — no files are uploaded anywhere. Runs cross-platform (Windows, macOS, Linux).

## Scope (v1 tools — "Core set")

1. Merge PDFs
2. Split PDF
3. Compress PDF
4. JPG to PDF
5. PDF to JPG
6. PDF to Word
7. Word to PDF
8. Rotate PDF
9. Unlock PDF (remove password)

## Architecture

- **Single FastAPI app** serving both the JSON API and the static frontend. One process, one port.
- **No build step** for the frontend: vanilla HTML/CSS/JS served by FastAPI's `StaticFiles`.
- Frontend: ilovepdf-inspired look — white background, orange/blue accents, grid of tool cards on the homepage, large dropzone on tool pages.
- Single-user, no accounts, no file history.

### Dependencies

- `fastapi`, `uvicorn` — server
- `pypdf` — merge, split, rotate, unlock, compress
- `Pillow` — JPG→PDF, PDF→JPG
- `pdf2image` — PDF→JPG rendering
- `pdf2docx` — PDF→Word
- `python-docx` — reading DOCX (metadata)
- `reportlab` — building PDFs from images
- `pikepdf` — best-effort compression fallback
- LibreOffice (external binary) — Word→PDF; auto-detected per-OS:
  - Linux: `soffice` / `libreoffice` from PATH
  - macOS: `/Applications/LibreOffice.app/Contents/MacOS/soffice`
  - Windows: `C:\Program Files\LibreOffice\program\soffice.exe`
  - If not found, Word→PDF tools return a clear, friendly error.

## Data flow

1. `POST /api/upload` — stores uploaded files in a per-run temp dir under `uploads/`, returns `{file_id, name, size, pages}`.
2. `POST /api/process/{tool}` — receives tool name, file ids, and tool options; dispatches to a per-tool handler; writes output to `outputs/`; returns `{job_id, file_id, name, size}`.
3. `GET /api/download/{file_id}` — streams the result file as attachment.
4. Cleanup: files older than 1 hour are deleted on each process request (lazy sweep).

## Tool behavior

| Tool | Options | Library |
|---|---|---|
| merge | (none) | pypdf PdfWriter, order = upload order |
| split | mode: `all` (one file per page) or `range` (e.g. `2-5`) | pypdf |
| compress | level: low/medium/high | pypdf re-save + pikepdf fallback |
| rotate | angle: 90/180/270, direction cw/ccw, all or selected pages | pypdf |
| unlock | password | pypdf decrypt, re-save without encryption |
| jpg-to-pdf | images → single PDF, page size auto | Pillow/reportlab |
| pdf-to-jpg | quality/dpi, all pages or range | pdf2image + Pillow, output as ZIP if >1 image |
| word-to-pdf | (none) | LibreOffice headless |
| pdf-to-word | (none) | pdf2docx |

## API surface

- `GET /` → homepage (static)
- `GET /tool/{tool}` → tool page (static)
- `POST /api/upload` → `{file_id, name, size, pages}`
- `POST /api/process/{tool}` → `{job_id, file_id, name, size}` or `{error}`
- `GET /api/download/{file_id}` → file stream

## Frontend structure

```
app/static/
  index.html        — homepage: header + tool card grid
  tool.html         — generic tool page driven by ?tool= param
  result.html       — success page with download button
  css/style.css
  js/common.js      — dropzone, file list, toast, fetch helpers
  js/tool-config.js — per-tool metadata (name, icon, options, accepted types)
  js/process.js     — upload → process → download flow
```

- Dropzone: drag-drop + click to browse; multiple files for merge/jpg-to-pdf; single file for the rest.
- Processing shows a spinner overlay; errors surface as a toast.
- Result page: download button, "process another file" link back to the tool.

## Error handling

- Every handler wraps exceptions → `{error: "human-readable message"}` with proper status code.
- Unknown tool → 404. Missing file id → 404. Wrong password on unlock → 422 with clear message.
- LibreOffice not found → 503 with install hint.
- Frontend shows errors via toast, never a blank page.

## Testing

- pytest + FastAPI TestClient.
- Fixtures generate sample PDFs (via reportlab) and a password-protected PDF (pypdf).
- Tests: upload → merge round-trip (page count = sum), split (counts + range correctness), rotate (page dims swap), unlock (decrypt succeeds), jpg-to-pdf (round-trip via pdf2image), pdf-to-word produces .docx (skip if LibreOffice absent).
- Frontend: manual smoke check per tool; no unit test framework for JS in v1.

## Out of scope (v2 candidates)

- OCR, watermark, page numbers, repair, PDF→Excel/PPT, HTML→PDF
- Batch limits, concurrency controls, accounts
- Dark mode
