# pdf-studio Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** A local, single-user, cross-platform web app with the 9 core ilovePDF tools (merge, split, compress, rotate, unlock, JPG↔PDF, Word↔PDF), ilovepdf-inspired UI, all processing on the user's machine.

**Architecture:** Single FastAPI app serves the JSON API and a static vanilla HTML/CSS/JS frontend. Each tool is a module in `app/tools/` exposing a `ToolSpec` dataclass (id, title, accepted extensions, multi-file flag, options, handler). A registry maps tool ids → specs; `POST /api/process/{tool}` dispatches to `spec.handler`. Uploaded files and outputs live in a data dir; a lazy sweep deletes anything older than 1 hour.

**Tech Stack:** Python ≥3.10, FastAPI, uvicorn, pypdf, pikepdf, Pillow, PyMuPDF (fitz), pdf2docx, python-docx, reportlab (tests + fixtures), LibreOffice (external, Word→PDF only). Frontend: vanilla HTML/CSS/JS, no build step.

## Global Constraints

- Python ≥ 3.10. All pip dependencies must have Windows/macOS/Linux wheels (no poppler/ghostscript — PDF→JPG uses PyMuPDF, compress uses pikepdf).
- Tool ids are kebab-case: `merge`, `split`, `compress`, `rotate`, `unlock`, `jpg-to-pdf`, `pdf-to-jpg`, `word-to-pdf`, `pdf-to-word`.
- Every tool handler signature: `def run(files: list[Path], options: dict, out_dir: Path) -> list[Path]`. Raises `ToolError(message, status)` for user-facing errors.
- API shapes: `POST /api/upload` (multipart, one file per request) → `{"file": {id, name, size}}`; `POST /api/process/{tool}` (JSON `{file_ids: [...], options: {...}}`) → `{"files": [{file_id, name, size}]}`; `GET /api/download/{file_id}` → file stream. Errors → `{"detail": message}` (FastAPI default), status 404/422/503.
- Files older than 3600 seconds are deleted by `Storage.sweep()` on app creation.
- Word→PDF requires LibreOffice; when absent the handler raises `ToolError(..., status=503)` with an install hint. PDF→Word must NOT require LibreOffice.
- `create_app(storage_root: Path | None = None) -> FastAPI` factory in `app/main.py`; default root is `config.DATA_DIR` (`./data`). Tests always pass `tmp_path`.
- Frontend: no build step; served by `StaticFiles(..., html=True)` mounted at `/` AFTER all API routes are registered.
- Commit after every task. Tests run with `pytest` (TestClient), conftest lives in `tests/conftest.py`.

---

### Task 1: Project scaffold, config, test fixtures

**Files:**
- Create: `pyproject.toml`
- Create: `app/__init__.py` (empty)
- Create: `app/config.py`
- Create: `tests/__init__.py` (empty)
- Create: `tests/conftest.py`
- Create: `.gitignore`

**Interfaces:**
- Consumes: nothing.
- Produces: `app.config.DATA_DIR`, `app.config.STATIC_DIR`, `app.config.CLEANUP_AGE_SECONDS` (int, 3600); pytest fixtures `client` (TestClient bound to `create_app(tmp_path)`), `sample_pdf` (Path, 3 pages), `sample_pdf_2` (Path, 2 pages), `protected_pdf` (Path, password `secret`). Fixtures rely on `app.main.create_app` which is added in Task 10 — so in Task 1 the `client` fixture is written but only exercised once Task 10 lands. All other fixtures are exercised by Task 2+ tests.

- [ ] **Step 1: Write pyproject.toml, config, .gitignore**

`pyproject.toml`:
```toml
[build-system]
requires = ["setuptools>=68"]
build-backend = "setuptools.build_meta"

[project]
name = "pdf-studio"
version = "0.1.0"
description = "Local ilovePDF-style PDF tools, all processing on your machine"
requires-python = ">=3.10"
dependencies = [
    "fastapi>=0.110",
    "uvicorn>=0.29",
    "python-multipart>=0.0.9",
    "pypdf>=4.0",
    "pikepdf>=8.0",
    "Pillow>=10.0",
    "PyMuPDF>=1.24",
    "pdf2docx>=0.5.8",
    "python-docx>=1.1",
    "reportlab>=4.0",
]

[project.optional-dependencies]
dev = ["pytest>=8.0", "httpx>=0.27"]

[tool.setuptools.packages.find]
include = ["app*"]

[tool.pytest.ini_options]
testpaths = ["tests"]
```

`app/config.py`:
```python
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"
STATIC_DIR = BASE_DIR / "app" / "static"
CLEANUP_AGE_SECONDS = 3600
```

`.gitignore`:
```
data/
__pycache__/
*.pyc
.venv/
.pytest_cache/
```

- [ ] **Step 2: Write test fixtures**

`tests/conftest.py`:
```python
import pytest
from pathlib import Path

from fastapi.testclient import TestClient
from pypdf import PdfReader, PdfWriter
from reportlab.pdfgen import canvas

from app.main import create_app


def make_pdf(path: Path, pages: int = 1) -> Path:
    c = canvas.Canvas(str(path))
    for i in range(pages):
        c.drawString(72, 720, f"Page {i + 1}")
        c.showPage()
    c.save()
    return path


@pytest.fixture
def client(tmp_path):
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
```

- [ ] **Step 3: Install deps and verify imports**

Run:
```bash
python -m venv .venv && .venv/bin/pip install -e ".[dev]"
.venv/bin/python -c "from app import config; print(config.CLEANUP_AGE_SECONDS, config.STATIC_DIR)"
```
Expected: prints `3600 .../app/static`.

Note: `tests/conftest.py` imports `app.main.create_app`, which does not exist until Task 10 — so `pytest` collection will fail until then. From Task 2 through Task 9, run only individual test files that don't use the `client` fixture. From Task 10 onward, `pytest` runs everything.

- [ ] **Step 4: Commit**

```bash
git add pyproject.toml app/ config.py .gitignore tests/
git commit -m "chore: scaffold project with config and test fixtures"
```

---

### Task 2: Storage module

**Files:**
- Create: `app/storage.py`
- Test: `tests/test_storage.py`

**Interfaces:**
- Consumes: nothing.
- Produces: `app.storage.FileRecord` dataclass `(id: str, name: str, path: Path, size: int)`; `app.storage.Storage` class:
  - `Storage(root: Path)` — creates `root/uploads/` and `root/outputs/`
  - `save_upload(name: str, data: bytes) -> FileRecord` (id = uuid4().hex; file stored as `<id>_<name>`)
  - `get_upload(file_id: str) -> FileRecord | None`
  - `register_output(path: Path, display_name: str) -> FileRecord` — renames `path` (inside outputs dir) to `<newid>_<display_name>`
  - `get_output(file_id: str) -> FileRecord | None`
  - `sweep(max_age_seconds: int = 3600) -> int` — deletes files older than max age, returns count deleted
  - Both `get_*` match `<id>_<name>` and bare `<id>` filenames.

- [ ] **Step 1: Write the failing test**

`tests/test_storage.py`:
```python
import os
import time

from app.storage import Storage


def test_save_and_get_upload(tmp_path):
    s = Storage(tmp_path)
    rec = s.save_upload("doc.pdf", b"%PDF-1.4 fake")
    assert rec.name == "doc.pdf"
    assert rec.size == len(b"%PDF-1.4 fake")
    got = s.get_upload(rec.id)
    assert got is not None
    assert got.name == "doc.pdf"
    assert got.path.read_bytes() == b"%PDF-1.4 fake"


def test_get_missing_upload(tmp_path):
    s = Storage(tmp_path)
    assert s.get_upload("nope") is None


def test_register_and_get_output(tmp_path):
    s = Storage(tmp_path)
    out = s.outputs_dir / "merged.pdf"
    out.write_bytes(b"%PDF-1.4 result")
    rec = s.register_output(out, "merged.pdf")
    assert rec.name == "merged.pdf"
    assert rec.path.exists()
    got = s.get_output(rec.id)
    assert got is not None
    assert got.path.read_bytes() == b"%PDF-1.4 result"


def test_sweep_deletes_old_files(tmp_path):
    s = Storage(tmp_path)
    old = s.save_upload("old.pdf", b"old")
    fresh = s.save_upload("fresh.pdf", b"fresh")
    os.utime(old.path, (time.time() - 7200, time.time() - 7200))
    deleted = s.sweep(max_age_seconds=3600)
    assert deleted == 1
    assert s.get_upload(old.id) is None
    assert s.get_upload(fresh.id) is not None


def test_sweep_keeps_fresh_files(tmp_path):
    s = Storage(tmp_path)
    rec = s.save_upload("a.pdf", b"a")
    assert s.sweep(max_age_seconds=3600) == 0
    assert s.get_upload(rec.id) is not None
```

- [ ] **Step 2: Run test to verify it fails**

Run: `.venv/bin/pytest tests/test_storage.py -v`
Expected: FAIL with `ModuleNotFoundError: No module named 'app.storage'`

- [ ] **Step 3: Write the implementation**

`app/storage.py`:
```python
from __future__ import annotations

import time
import uuid
from dataclasses import dataclass
from pathlib import Path


@dataclass
class FileRecord:
    id: str
    name: str
    path: Path
    size: int


class Storage:
    def __init__(self, root: Path):
        self.uploads_dir = root / "uploads"
        self.outputs_dir = root / "outputs"
        self.uploads_dir.mkdir(parents=True, exist_ok=True)
        self.outputs_dir.mkdir(parents=True, exist_ok=True)

    def save_upload(self, name: str, data: bytes) -> FileRecord:
        file_id = uuid.uuid4().hex
        safe_name = Path(name).name
        path = self.uploads_dir / f"{file_id}_{safe_name}"
        path.write_bytes(data)
        return FileRecord(id=file_id, name=safe_name, path=path, size=len(data))

    def get_upload(self, file_id: str) -> FileRecord | None:
        return self._find(self.uploads_dir, file_id)

    def register_output(self, path: Path, display_name: str) -> FileRecord:
        file_id = uuid.uuid4().hex
        renamed = self.outputs_dir / f"{file_id}_{display_name}"
        path.rename(renamed)
        return FileRecord(
            id=file_id, name=display_name, path=renamed, size=renamed.stat().st_size
        )

    def get_output(self, file_id: str) -> FileRecord | None:
        return self._find(self.outputs_dir, file_id)

    def sweep(self, max_age_seconds: int = 3600) -> int:
        now = time.time()
        deleted = 0
        for directory in (self.uploads_dir, self.outputs_dir):
            for f in directory.iterdir():
                if f.is_file() and now - f.stat().st_mtime > max_age_seconds:
                    f.unlink(missing_ok=True)
                    deleted += 1
        return deleted

    @staticmethod
    def _find(directory: Path, file_id: str) -> FileRecord | None:
        for f in directory.iterdir():
            if f.name == file_id:
                return FileRecord(id=file_id, name="unknown", path=f, size=f.stat().st_size)
            if f.name.startswith(file_id + "_"):
                return FileRecord(
                    id=file_id,
                    name=f.name.split("_", 1)[1],
                    path=f,
                    size=f.stat().st_size,
                )
        return None
```

- [ ] **Step 4: Run test to verify it passes**

Run: `.venv/bin/pytest tests/test_storage.py -v`
Expected: 5 PASSED

- [ ] **Step 5: Commit**

```bash
git add app/storage.py tests/test_storage.py
git commit -m "feat: add Storage module with upload/output records and sweep"
```

---

### Task 3: LibreOffice detection

**Files:**
- Create: `app/soffice.py`
- Test: `tests/test_soffice.py`

**Interfaces:**
- Consumes: nothing.
- Produces: `app.soffice.find_soffice() -> Path | None` (lru_cached), `app.soffice.libreoffice_available() -> bool`, module constant `app.soffice.CANDIDATES` (list of candidate names/paths — monkeypatchable in tests).

- [ ] **Step 1: Write the failing test**

`tests/test_soffice.py`:
```python
from pathlib import Path

import app.soffice as soffice


def test_finds_candidate(tmp_path, monkeypatch):
    fake = tmp_path / "soffice"
    fake.write_text("#!/bin/sh")
    monkeypatch.setattr(soffice, "CANDIDATES", [str(fake)])
    soffice.find_soffice.cache_clear()
    assert soffice.find_soffice() == fake


def test_returns_none_when_missing(tmp_path, monkeypatch):
    monkeypatch.setattr(soffice, "CANDIDATES", [str(tmp_path / "nope")])
    soffice.find_soffice.cache_clear()
    assert soffice.find_soffice() is None
    assert soffice.libreoffice_available() is False


def test_uses_path_for_bare_name(tmp_path, monkeypatch):
    fake = tmp_path / "soffice"
    fake.write_text("#!/bin/sh")
    monkeypatch.setattr(soffice, "CANDIDATES", ["soffice"])
    monkeypatch.setattr(soffice.shutil, "which", lambda name: str(fake))
    soffice.find_soffice.cache_clear()
    assert soffice.find_soffice() == fake
```

- [ ] **Step 2: Run test to verify it fails**

Run: `.venv/bin/pytest tests/test_soffice.py -v`
Expected: FAIL with `ModuleNotFoundError: No module named 'app.soffice'`

- [ ] **Step 3: Write the implementation**

`app/soffice.py`:
```python
from __future__ import annotations

import shutil
from functools import lru_cache
from pathlib import Path

CANDIDATES = [
    "soffice",
    "libreoffice",
    r"C:\Program Files\LibreOffice\program\soffice.exe",
    "/Applications/LibreOffice.app/Contents/MacOS/soffice",
]


@lru_cache(maxsize=1)
def find_soffice() -> Path | None:
    for candidate in CANDIDATES:
        if "/" in candidate or "\\" in candidate:
            path = Path(candidate)
            if path.exists():
                return path
        else:
            found = shutil.which(candidate)
            if found:
                return Path(found)
    return None


def libreoffice_available() -> bool:
    return find_soffice() is not None
```

- [ ] **Step 4: Run test to verify it passes**

Run: `.venv/bin/pytest tests/test_soffice.py -v`
Expected: 3 PASSED

- [ ] **Step 5: Commit**

```bash
git add app/soffice.py tests/test_soffice.py
git commit -m "feat: add cross-platform LibreOffice binary detection"
```

---

### Task 4: Tool core types, range parser, merge + rotate tools

**Files:**
- Create: `app/tools/__init__.py`
- Create: `app/tools/ranges.py`
- Create: `app/tools/merge.py`
- Create: `app/tools/rotate.py`
- Test: `tests/test_tools_merge.py`, `tests/test_tools_rotate.py`

**Interfaces:**
- Consumes: `tests.conftest.make_pdf`, `sample_pdf`, `sample_pdf_2` fixtures.
- Produces (used by every later task):
  - `app.tools.ToolError(Exception)` — `ToolError(message: str, status: int = 422)` with `.status` attr
  - `app.tools.OptionSpec` frozen dataclass: fields `name: str`, `label: str`, `kind: str = "select"`, `values: tuple[str, ...] = ()`, `default: str = ""`, `placeholder: str = ""`
  - `app.tools.ToolSpec` frozen dataclass: fields `id: str`, `title: str`, `accepts: tuple[str, ...]`, `multiple: bool`, `handler: Callable[[list[Path], dict, Path], list[Path]]`, `options: tuple[OptionSpec, ...] = ()`
  - `app.tools.TOOLS: dict[str, ToolSpec]` — built by importing the 9 tool modules, each exposing `SPEC: ToolSpec`
  - `app.tools.ranges.parse_range(spec: str, total: int) -> tuple[int, int]` (1-based inclusive; raises ToolError on invalid)
  - `merge.run(files, options, out_dir) -> list[Path]` — merges in given order into `out_dir/merged.pdf`
  - `rotate.run(files, options, out_dir) -> list[Path]` — options `{"angle": "90"|"180"|"270"}`, output `out_dir/rotated.pdf`
  - **Note:** `TOOLS` is populated by `app/tools/__init__.py` importing all 9 modules — so `pytest` collection of `app.tools` fails until Task 9 finishes (missing modules raise ImportError). Do not run tests that import `app.tools` until Task 9. Tasks 4–9 tests import individual tool modules directly (`from app.tools.merge import SPEC`).

- [ ] **Step 1: Write the failing tests**

`tests/test_tools_merge.py`:
```python
from pypdf import PdfReader

from app.tools.merge import SPEC


def test_merge_two_pdfs_in_order(tmp_path, sample_pdf, sample_pdf_2):
    out = SPEC.handler([sample_pdf, sample_pdf_2], {}, tmp_path)
    assert len(out) == 1
    assert PdfReader(str(out[0])).get_num_pages() == 5


def test_merge_single_pdf(tmp_path, sample_pdf):
    out = SPEC.handler([sample_pdf], {}, tmp_path)
    assert len(out) == 1
    assert PdfReader(str(out[0])).get_num_pages() == 3


def test_merge_spec_metadata():
    assert SPEC.id == "merge"
    assert SPEC.multiple is True
    assert SPEC.accepts == ("pdf",)
```

`tests/test_tools_rotate.py`:
```python
from pypdf import PdfReader

from app.tools.rotate import SPEC


def test_rotate_90(tmp_path, sample_pdf):
    out = SPEC.handler([sample_pdf], {"angle": "90"}, tmp_path)
    reader = PdfReader(str(out[0]))
    assert reader.get_num_pages() == 3
    assert all(p.rotation == 90 for p in reader.pages)


def test_rotate_180(tmp_path, sample_pdf):
    out = SPEC.handler([sample_pdf], {"angle": "180"}, tmp_path)
    assert all(p.rotation == 180 for p in PdfReader(str(out[0])).pages)


def test_rotate_rejects_bad_angle(tmp_path, sample_pdf):
    import pytest
    from app.tools import ToolError

    with pytest.raises(ToolError):
        SPEC.handler([sample_pdf], {"angle": "45"}, tmp_path)


def test_rotate_spec_metadata():
    assert SPEC.id == "rotate"
    assert SPEC.multiple is False
    assert SPEC.options[0].name == "angle"
    assert SPEC.options[0].values == ("90", "180", "270")
```

- [ ] **Step 2: Run tests to verify they fail**

Run: `.venv/bin/pytest tests/test_tools_merge.py tests/test_tools_rotate.py -v`
Expected: FAIL with `ModuleNotFoundError: No module named 'app.tools.merge'`

- [ ] **Step 3: Write the implementation**

`app/tools/__init__.py`:
```python
from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable

Handler = Callable[[list[Path], dict, Path], list[Path]]


class ToolError(Exception):
    def __init__(self, message: str, status: int = 422):
        super().__init__(message)
        self.status = status


@dataclass(frozen=True)
class OptionSpec:
    name: str
    label: str
    kind: str = "select"
    values: tuple[str, ...] = ()
    default: str = ""
    placeholder: str = ""


@dataclass(frozen=True)
class ToolSpec:
    id: str
    title: str
    accepts: tuple[str, ...]
    multiple: bool
    handler: Handler = field(compare=False)
    options: tuple[OptionSpec, ...] = ()


TOOLS: dict[str, ToolSpec] = {}
```

`app/tools/ranges.py`:
```python
from . import ToolError


def parse_range(spec: str, total: int) -> tuple[int, int]:
    try:
        parts = spec.split("-")
        if len(parts) == 1:
            a = b = int(parts[0])
        elif len(parts) == 2:
            a, b = int(parts[0]), int(parts[1])
        else:
            raise ToolError(f"Invalid range: {spec}")
    except ValueError:
        raise ToolError(f"Invalid range: {spec}")
    if a < 1 or b > total or a > b:
        raise ToolError(f"Invalid range '{spec}' — document has {total} pages")
    return a, b
```

`app/tools/merge.py`:
```python
from pypdf import PdfReader, PdfWriter

from . import ToolSpec


def run(files: list, options: dict, out_dir) -> list:
    writer = PdfWriter()
    for f in files:
        reader = PdfReader(str(f))
        for page in reader.pages:
            writer.add_page(page)
    out = out_dir / "merged.pdf"
    with out.open("wb") as fh:
        writer.write(fh)
    return [out]


SPEC = ToolSpec(
    id="merge",
    title="Merge PDF",
    accepts=("pdf",),
    multiple=True,
    handler=run,
)
```

`app/tools/rotate.py`:
```python
from pypdf import PdfReader, PdfWriter

from . import ToolError, OptionSpec, ToolSpec


def run(files: list, options: dict, out_dir) -> list:
    angle = int(options.get("angle", "90"))
    if angle not in (90, 180, 270):
        raise ToolError("Rotation angle must be 90, 180 or 270")
    reader = PdfReader(str(files[0]))
    writer = PdfWriter()
    for page in reader.pages:
        page.rotate(angle)
        writer.add_page(page)
    out = out_dir / "rotated.pdf"
    with out.open("wb") as fh:
        writer.write(fh)
    return [out]


SPEC = ToolSpec(
    id="rotate",
    title="Rotate PDF",
    accepts=("pdf",),
    multiple=False,
    handler=run,
    options=(
        OptionSpec("angle", "Angle", "select", ("90", "180", "270"), "90"),
    ),
)
```

- [ ] **Step 4: Run tests to verify they pass**

Run: `.venv/bin/pytest tests/test_tools_merge.py tests/test_tools_rotate.py -v`
Expected: 4 + 4 PASSED

- [ ] **Step 5: Commit**

```bash
git add app/tools/ tests/test_tools_merge.py tests/test_tools_rotate.py
git commit -m "feat: add tool core types, range parser, merge and rotate tools"
```

---

### Task 5: Split + Unlock tools

**Files:**
- Create: `app/tools/split.py`
- Create: `app/tools/unlock.py`
- Test: `tests/test_tools_split.py`, `tests/test_tools_unlock.py`

**Interfaces:**
- Consumes: `ToolSpec`, `OptionSpec`, `ToolError` from `app.tools`; `parse_range` from `app.tools.ranges`; conftest fixtures.
- Produces:
  - `split.run(files, options, out_dir) -> list[Path]` — options `{"mode": "all"|"range", "range": "2-5"}`; outputs `out_dir/split_<n>.pdf`
  - `unlock.run(files, options, out_dir) -> list[Path]` — options `{"password": str}`; output `out_dir/unlocked.pdf`; wrong password → `ToolError("Incorrect password", 422)`

- [ ] **Step 1: Write the failing tests**

`tests/test_tools_split.py`:
```python
from pypdf import PdfReader

from app.tools.split import SPEC


def test_split_all_pages(tmp_path, sample_pdf):
    out = SPEC.handler([sample_pdf], {"mode": "all"}, tmp_path)
    assert len(out) == 3
    assert all(PdfReader(str(p)).get_num_pages() == 1 for p in out)


def test_split_range(tmp_path, sample_pdf):
    out = SPEC.handler([sample_pdf], {"mode": "range", "range": "2-3"}, tmp_path)
    assert len(out) == 1
    assert PdfReader(str(out[0])).get_num_pages() == 2


def test_split_single_page_notation(tmp_path, sample_pdf):
    out = SPEC.handler([sample_pdf], {"mode": "range", "range": "2"}, tmp_path)
    assert PdfReader(str(out[0])).get_num_pages() == 1


def test_split_invalid_range(tmp_path, sample_pdf):
    import pytest
    from app.tools import ToolError

    with pytest.raises(ToolError):
        SPEC.handler([sample_pdf], {"mode": "range", "range": "2-9"}, tmp_path)
```

`tests/test_tools_unlock.py`:
```python
from pypdf import PdfReader

from app.tools.unlock import SPEC


def test_unlock_with_password(tmp_path, protected_pdf):
    out = SPEC.handler([protected_pdf], {"password": "secret"}, tmp_path)
    reader = PdfReader(str(out[0]))
    assert reader.is_encrypted is False
    assert reader.get_num_pages() == 2


def test_unlock_wrong_password(tmp_path, protected_pdf):
    import pytest
    from app.tools import ToolError

    with pytest.raises(ToolError) as excinfo:
        SPEC.handler([protected_pdf], {"password": "wrong"}, tmp_path)
    assert excinfo.value.status == 422


def test_unlock_unencrypted_pdf_passes_through(tmp_path, sample_pdf):
    out = SPEC.handler([sample_pdf], {"password": ""}, tmp_path)
    assert PdfReader(str(out[0])).get_num_pages() == 3
```

- [ ] **Step 2: Run tests to verify they fail**

Run: `.venv/bin/pytest tests/test_tools_split.py tests/test_tools_unlock.py -v`
Expected: FAIL with `ModuleNotFoundError: No module named 'app.tools.split'`

- [ ] **Step 3: Write the implementation**

`app/tools/split.py`:
```python
from pypdf import PdfReader, PdfWriter

from . import OptionSpec, ToolSpec
from .ranges import parse_range


def run(files: list, options: dict, out_dir) -> list:
    reader = PdfReader(str(files[0]))
    total = len(reader.pages)
    mode = options.get("mode", "all")
    if mode == "all":
        ranges = [(i, i) for i in range(1, total + 1)]
    else:
        ranges = [parse_range(str(options.get("range", "1")), total)]
    outputs = []
    for idx, (a, b) in enumerate(ranges, 1):
        writer = PdfWriter()
        for i in range(a - 1, b):
            writer.add_page(reader.pages[i])
        out = out_dir / f"split_{idx}.pdf"
        with out.open("wb") as fh:
            writer.write(fh)
        outputs.append(out)
    return outputs


SPEC = ToolSpec(
    id="split",
    title="Split PDF",
    accepts=("pdf",),
    multiple=False,
    handler=run,
    options=(
        OptionSpec("mode", "Mode", "select", ("all", "range"), "all"),
        OptionSpec("range", "Page range", "text", default="", placeholder="e.g. 2-5"),
    ),
)
```

`app/tools/unlock.py`:
```python
from pypdf import PdfReader, PdfWriter

from . import OptionSpec, ToolError, ToolSpec


def run(files: list, options: dict, out_dir) -> list:
    reader = PdfReader(str(files[0]))
    if reader.is_encrypted:
        password = options.get("password", "")
        if not reader.decrypt(password):
            raise ToolError("Incorrect password", status=422)
    writer = PdfWriter()
    for page in reader.pages:
        writer.add_page(page)
    out = out_dir / "unlocked.pdf"
    with out.open("wb") as fh:
        writer.write(fh)
    return [out]


SPEC = ToolSpec(
    id="unlock",
    title="Unlock PDF",
    accepts=("pdf",),
    multiple=False,
    handler=run,
    options=(
        OptionSpec("password", "Password", "password", default="", placeholder="File password"),
    ),
)
```

- [ ] **Step 4: Run tests to verify they pass**

Run: `.venv/bin/pytest tests/test_tools_split.py tests/test_tools_unlock.py -v`
Expected: 4 + 3 PASSED

- [ ] **Step 5: Commit**

```bash
git add app/tools/split.py app/tools/unlock.py tests/test_tools_split.py tests/test_tools_unlock.py
git commit -m "feat: add split and unlock tools"
```

---

### Task 6: PDF → JPG tool

**Files:**
- Create: `app/tools/pdf_to_jpg.py`
- Test: `tests/test_tools_pdf_to_jpg.py`

**Interfaces:**
- Consumes: `ToolSpec`, `OptionSpec`, `ToolError`; `parse_range`; conftest fixtures.
- Produces: `pdf_to_jpg.run(files, options, out_dir) -> list[Path]` — options `{"mode": "all"|"range", "range": "2-5", "dpi": "100"|"150"|"300"}`; outputs `out_dir/page_<n>.jpg`.

- [ ] **Step 1: Write the failing test**

`tests/test_tools_pdf_to_jpg.py`:
```python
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
    low = SPEC.handler([sample_pdf], {"dpi": "100"}, tmp_path)
    high = SPEC.handler([sample_pdf], {"dpi": "300"}, tmp_path)
    low_bytes = sum(p.stat().st_size for p in low)
    high_bytes = sum(p.stat().st_size for p in high)
    assert high_bytes > low_bytes
```

- [ ] **Step 2: Run test to verify it fails**

Run: `.venv/bin/pytest tests/test_tools_pdf_to_jpg.py -v`
Expected: FAIL with `ModuleNotFoundError: No module named 'app.tools.pdf_to_jpg'`

- [ ] **Step 3: Write the implementation**

`app/tools/pdf_to_jpg.py`:
```python
import fitz

from . import OptionSpec, ToolError, ToolSpec
from .ranges import parse_range


def run(files: list, options: dict, out_dir) -> list:
    try:
        dpi = int(options.get("dpi", "150"))
    except ValueError:
        raise ToolError("DPI must be a number")
    if not 50 <= dpi <= 600:
        raise ToolError("DPI must be between 50 and 600")
    doc = fitz.open(str(files[0]))
    total = doc.page_count
    if options.get("mode", "all") == "all":
        pages = list(range(total))
    else:
        a, b = parse_range(str(options.get("range", "1")), total)
        pages = list(range(a - 1, b))
    zoom = dpi / 72
    outputs = []
    for pno in pages:
        pix = doc[pno].get_pixmap(matrix=fitz.Matrix(zoom, zoom))
        out = out_dir / f"page_{pno + 1}.jpg"
        pix.save(str(out), jpg_quality=90)
        outputs.append(out)
    doc.close()
    return outputs


SPEC = ToolSpec(
    id="pdf-to-jpg",
    title="PDF to JPG",
    accepts=("pdf",),
    multiple=False,
    handler=run,
    options=(
        OptionSpec("dpi", "Quality", "select", ("100", "150", "300"), "150"),
        OptionSpec("mode", "Pages", "select", ("all", "range"), "all"),
        OptionSpec("range", "Page range", "text", default="", placeholder="e.g. 2-5"),
    ),
)
```

- [ ] **Step 4: Run test to verify it passes**

Run: `.venv/bin/pytest tests/test_tools_pdf_to_jpg.py -v`
Expected: 3 PASSED

- [ ] **Step 5: Commit**

```bash
git add app/tools/pdf_to_jpg.py tests/test_tools_pdf_to_jpg.py
git commit -m "feat: add pdf-to-jpg tool via PyMuPDF"
```

---

### Task 7: JPG → PDF tool

**Files:**
- Create: `app/tools/jpg_to_pdf.py`
- Test: `tests/test_tools_jpg_to_pdf.py`

**Interfaces:**
- Consumes: `ToolSpec`, `ToolError`; Pillow.
- Produces: `jpg_to_pdf.run(files, options, out_dir) -> list[Path]` — accepts jpg/jpeg/png/webp, RGBA/P → RGB; output `out_dir/images.pdf`.

- [ ] **Step 1: Write the failing test**

`tests/test_tools_jpg_to_pdf.py`:
```python
from pathlib import Path

from PIL import Image
from pypdf import PdfReader

from app.tools.jpg_to_pdf import SPEC


def make_jpg(path: Path, color=(255, 0, 0)) -> Path:
    Image.new("RGB", (100, 80), color).save(path)
    return path


def test_two_images_to_pdf(tmp_path):
    files = [make_jpg(tmp_path / "a.jpg"), make_jpg(tmp_path / "b.png", (0, 255, 0))]
    out = SPEC.handler(files, {}, tmp_path)
    assert len(out) == 1
    assert PdfReader(str(out[0])).get_num_pages() == 2


def test_one_image_to_pdf(tmp_path):
    files = [make_jpg(tmp_path / "a.jpg")]
    out = SPEC.handler(files, {}, tmp_path)
    assert PdfReader(str(out[0])).get_num_pages() == 1


def test_handles_rgba_png(tmp_path):
    path = tmp_path / "rgba.png"
    Image.new("RGBA", (50, 50), (255, 0, 0, 128)).save(path)
    out = SPEC.handler([path], {}, tmp_path)
    assert PdfReader(str(out[0])).get_num_pages() == 1


def test_rejects_corrupt_image(tmp_path):
    bad = tmp_path / "bad.jpg"
    bad.write_bytes(b"not an image")
    import pytest
    from app.tools import ToolError

    with pytest.raises(ToolError):
        SPEC.handler([bad], {}, tmp_path)
```

- [ ] **Step 2: Run test to verify it fails**

Run: `.venv/bin/pytest tests/test_tools_jpg_to_pdf.py -v`
Expected: FAIL with `ModuleNotFoundError: No module named 'app.tools.jpg_to_pdf'`

- [ ] **Step 3: Write the implementation**

`app/tools/jpg_to_pdf.py`:
```python
from PIL import Image

from . import ToolError, ToolSpec


def run(files: list, options: dict, out_dir) -> list:
    if not files:
        raise ToolError("No images provided")
    images = []
    for f in files:
        try:
            im = Image.open(f)
            im.load()
        except Exception:
            raise ToolError(f"Cannot read image: {f.name}")
        if im.mode in ("RGBA", "LA", "P"):
            im = im.convert("RGB")
        images.append(im)
    out = out_dir / "images.pdf"
    images[0].save(
        out,
        "PDF",
        resolution=150,
        save_all=True,
        append_images=images[1:],
    )
    return [out]


SPEC = ToolSpec(
    id="jpg-to-pdf",
    title="JPG to PDF",
    accepts=("jpg", "jpeg", "png", "webp"),
    multiple=True,
    handler=run,
)
```

- [ ] **Step 4: Run test to verify it passes**

Run: `.venv/bin/pytest tests/test_tools_jpg_to_pdf.py -v`
Expected: 4 PASSED

- [ ] **Step 5: Commit**

```bash
git add app/tools/jpg_to_pdf.py tests/test_tools_jpg_to_pdf.py
git commit -m "feat: add jpg-to-pdf tool"
```

---

### Task 8: Compress tool

**Files:**
- Create: `app/tools/compress.py`
- Test: `tests/test_tools_compress.py`

**Interfaces:**
- Consumes: `ToolSpec`, `OptionSpec`, `ToolError`; pikepdf.
- Produces: `compress.run(files, options, out_dir) -> list[Path]` — options `{"level": "low"|"medium"|"high"}`; output `out_dir/compressed.pdf`.

- [ ] **Step 1: Write the failing test**

`tests/test_tools_compress.py`:
```python
from pypdf import PdfReader

from app.tools.compress import SPEC


def test_compress_medium(tmp_path, sample_pdf):
    out = SPEC.handler([sample_pdf], {"level": "medium"}, tmp_path)
    assert len(out) == 1
    assert PdfReader(str(out[0])).get_num_pages() == 3
    assert out[0].stat().st_size <= sample_pdf.stat().st_size + 4096


def test_compress_high(tmp_path, sample_pdf):
    out = SPEC.handler([sample_pdf], {"level": "high"}, tmp_path)
    assert PdfReader(str(out[0])).get_num_pages() == 3


def test_compress_rejects_bad_level(tmp_path, sample_pdf):
    import pytest
    from app.tools import ToolError

    with pytest.raises(ToolError):
        SPEC.handler([sample_pdf], {"level": "extreme"}, tmp_path)
```

- [ ] **Step 2: Run test to verify it fails**

Run: `.venv/bin/pytest tests/test_tools_compress.py -v`
Expected: FAIL with `ModuleNotFoundError: No module named 'app.tools.compress'`

- [ ] **Step 3: Write the implementation**

`app/tools/compress.py`:
```python
import pikepdf

from . import OptionSpec, ToolError, ToolSpec


def run(files: list, options: dict, out_dir) -> list:
    level = options.get("level", "medium")
    if level not in ("low", "medium", "high"):
        raise ToolError("Compression level must be low, medium or high")
    src = pikepdf.open(str(files[0]))
    out = out_dir / "compressed.pdf"
    if level == "low":
        save_opts = dict(object_stream_mode=pikepdf.ObjectStreamMode.generate)
    elif level == "medium":
        save_opts = dict(
            object_stream_mode=pikepdf.ObjectStreamMode.generate,
            compress_streams=True,
        )
    else:
        save_opts = dict(
            object_stream_mode=pikepdf.ObjectStreamMode.generate,
            compress_streams=True,
            recompress_flate=True,
        )
    src.save(str(out), **save_opts)
    src.close()
    return [out]


SPEC = ToolSpec(
    id="compress",
    title="Compress PDF",
    accepts=("pdf",),
    multiple=False,
    handler=run,
    options=(
        OptionSpec("level", "Level", "select", ("low", "medium", "high"), "medium"),
    ),
)
```

- [ ] **Step 4: Run test to verify it passes**

Run: `.venv/bin/pytest tests/test_tools_compress.py -v`
Expected: 3 PASSED

- [ ] **Step 5: Commit**

```bash
git add app/tools/compress.py tests/test_tools_compress.py
git commit -m "feat: add compress tool via pikepdf"
```

---

### Task 9: Word ↔ PDF tools

**Files:**
- Create: `app/tools/pdf_to_word.py`
- Create: `app/tools/word_to_pdf.py`
- Test: `tests/test_tools_word.py`

**Interfaces:**
- Consumes: `ToolSpec`, `ToolError`; `find_soffice` from `app.soffice`; pdf2docx; python-docx; conftest fixtures.
- Produces:
  - `pdf_to_word.run(files, options, out_dir) -> list[Path]` — output `out_dir/output.docx`
  - `word_to_pdf.run(files, options, out_dir) -> list[Path]` — copies input to `out_dir/input.docx`, converts with LibreOffice; output `out_dir/input.pdf`; raises `ToolError(..., 503)` when LibreOffice missing.

- [ ] **Step 1: Write the failing test**

`tests/test_tools_word.py`:
```python
import pytest
from docx import Document
from pypdf import PdfReader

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
        with pytest.raises(Exception) as excinfo:
            WORD_TO_PDF.handler([make_docx(tmp_path / "doc.docx") and tmp_path / "doc.docx"], {}, tmp_path)
        assert excinfo.value.status == 503
    else:
        doc = tmp_path / "doc.docx"
        make_docx(doc)
        out = WORD_TO_PDF.handler([doc], {}, tmp_path)
        assert PdfReader(str(out[0])).get_num_pages() >= 1


def test_word_to_pdf_converts(tmp_path):
    pytest.importorskip("app.soffice")
    from app.soffice import find_soffice

    if find_soffice() is None:
        pytest.skip("LibreOffice not installed")
    doc = tmp_path / "doc.docx"
    make_docx(doc)
    out = WORD_TO_PDF.handler([doc], {}, tmp_path)
    assert out[0].suffix == ".pdf"
    assert PdfReader(str(out[0])).get_num_pages() >= 1
```

- [ ] **Step 2: Run tests to verify they fail**

Run: `.venv/bin/pytest tests/test_tools_word.py -v`
Expected: FAIL with `ModuleNotFoundError: No module named 'app.tools.pdf_to_word'`

- [ ] **Step 3: Write the implementation**

`app/tools/pdf_to_word.py`:
```python
from pdf2docx import Converter

from . import ToolError, ToolSpec


def run(files: list, options: dict, out_dir) -> list:
    out = out_dir / "output.docx"
    try:
        cv = Converter(str(files[0]))
        cv.convert(str(out))
        cv.close()
    except Exception as exc:
        raise ToolError(f"PDF to Word failed: {exc}", status=500)
    if not out.exists():
        raise ToolError("PDF to Word produced no output", status=500)
    return [out]


SPEC = ToolSpec(
    id="pdf-to-word",
    title="PDF to Word",
    accepts=("pdf",),
    multiple=False,
    handler=run,
)
```

`app/tools/word_to_pdf.py`:
```python
import subprocess

from ..soffice import find_soffice
from . import ToolError, ToolSpec


def run(files: list, options: dict, out_dir) -> list:
    soffice = find_soffice()
    if soffice is None:
        raise ToolError(
            "LibreOffice is not installed. Word to PDF requires it — "
            "install it from libreoffice.org",
            status=503,
        )
    tmp_in = out_dir / "input.docx"
    tmp_in.write_bytes(files[0].read_bytes())
    try:
        subprocess.run(
            [
                str(soffice),
                "--headless",
                "--convert-to",
                "pdf",
                "--outdir",
                str(out_dir),
                str(tmp_in),
            ],
            check=True,
            capture_output=True,
            timeout=120,
        )
    except subprocess.CalledProcessError as exc:
        detail = exc.stderr.decode(errors="replace")[:500]
        raise ToolError(f"LibreOffice conversion failed: {detail}", status=500)
    except subprocess.TimeoutExpired:
        raise ToolError("LibreOffice conversion timed out", status=500)
    out = out_dir / "input.pdf"
    if not out.exists():
        raise ToolError("LibreOffice produced no output", status=500)
    return [out]


SPEC = ToolSpec(
    id="word-to-pdf",
    title="Word to PDF",
    accepts=("docx",),
    multiple=False,
    handler=run,
)
```

- [ ] **Step 4: Run tests to verify they pass**

Run: `.venv/bin/pytest tests/test_tools_word.py -v`
Expected: PDF→Word tests pass (2); Word→PDF tests pass or skip depending on LibreOffice presence.

- [ ] **Step 5: Wire up the registry**

Now that all 9 modules exist, populate `TOOLS` in `app/tools/__init__.py`. Replace the `TOOLS: dict[str, ToolSpec] = {}` line with:

```python
from . import (
    compress,
    jpg_to_pdf,
    merge,
    pdf_to_jpg,
    pdf_to_word,
    rotate,
    split,
    unlock,
    word_to_pdf,
)

TOOLS: dict[str, ToolSpec] = {
    module.SPEC.id: module.SPEC
    for module in (
        merge,
        split,
        compress,
        rotate,
        unlock,
        jpg_to_pdf,
        pdf_to_jpg,
        word_to_pdf,
        pdf_to_word,
    )
}
```

Add `tests/test_tools_registry.py`:
```python
from app.tools import TOOLS


def test_registry_has_all_nine_tools():
    assert set(TOOLS.keys()) == {
        "merge", "split", "compress", "rotate", "unlock",
        "jpg-to-pdf", "pdf-to-jpg", "word-to-pdf", "pdf-to-word",
    }


def test_registry_specs_have_handlers():
    assert all(spec.handler is not None for spec in TOOLS.values())
```

Run: `.venv/bin/pytest tests/test_tools_word.py tests/test_tools_registry.py -v`
Expected: all PASSED

- [ ] **Step 6: Commit**

```bash
git add app/tools/ tests/test_tools_word.py tests/test_tools_registry.py
git commit -m "feat: add word-to-pdf and pdf-to-word tools, wire tool registry"
```

---

### Task 10: FastAPI application

**Files:**
- Create: `app/main.py`
- Test: `tests/test_api.py`

**Interfaces:**
- Consumes: `app.config`, `app.storage.Storage`, `app.tools.TOOLS`, `app.tools.ToolError`; conftest `client`, `sample_pdf`, `sample_pdf_2`, `protected_pdf` fixtures.
- Produces: `app.main.create_app(storage_root: Path | None = None) -> FastAPI`; module-level `app = create_app()`; routes:
  - `POST /api/upload` (multipart field `file`) → 200 `{"file": {id, name, size}}`; 400 on empty body
  - `POST /api/process/{tool}` (JSON) → 200 `{"files": [{file_id, name, size}]}`; 404 unknown tool; 422 no files / ToolError with status; 404 missing file
  - `GET /api/download/{file_id}` → 200 FileResponse; 404 unknown
  - `GET /` → index.html via StaticFiles mounted last

- [ ] **Step 1: Write the failing tests**

`tests/test_api.py`:
```python
from pypdf import PdfReader


def upload(client, path):
    with open(path, "rb") as fh:
        r = client.post("/api/upload", files={"file": (path.name, fh, "application/pdf")})
    assert r.status_code == 200, r.text
    return r.json()["file"]["id"]


def test_upload(client, sample_pdf):
    fid = upload(client, sample_pdf)
    assert isinstance(fid, str) and len(fid) == 32


def test_process_merge_roundtrip(client, sample_pdf, sample_pdf_2):
    ids = [upload(client, sample_pdf), upload(client, sample_pdf_2)]
    r = client.post("/api/process/merge", json={"file_ids": ids, "options": {}})
    assert r.status_code == 200, r.text
    out = r.json()["files"]
    assert len(out) == 1
    down = client.get(f"/api/download/{out[0]['file_id']}")
    assert down.status_code == 200
    assert len(down.content) == out[0]["size"]
    assert PdfReader(__import__("io").BytesIO(down.content)).get_num_pages() == 5


def test_process_unknown_tool(client, sample_pdf):
    fid = upload(client, sample_pdf)
    r = client.post("/api/process/does-not-exist", json={"file_ids": [fid], "options": {}})
    assert r.status_code == 404


def test_process_no_files(client):
    r = client.post("/api/process/merge", json={"file_ids": [], "options": {}})
    assert r.status_code == 422


def test_process_missing_file(client):
    r = client.post("/api/process/merge", json={"file_ids": ["nonexistent"], "options": {}})
    assert r.status_code == 404


def test_process_unlock_wrong_password(client, protected_pdf):
    fid = upload(client, protected_pdf)
    r = client.post(
        "/api/process/unlock",
        json={"file_ids": [fid], "options": {"password": "wrong"}},
    )
    assert r.status_code == 422
    assert "Incorrect password" in r.json()["detail"]


def test_download_missing(client):
    assert client.get("/api/download/nope").status_code == 404


def test_split_via_api(client, sample_pdf):
    fid = upload(client, sample_pdf)
    r = client.post("/api/process/split", json={"file_ids": [fid], "options": {"mode": "all"}})
    assert r.status_code == 200, r.text
    assert len(r.json()["files"]) == 3


def test_homepage_served(client):
    r = client.get("/")
    assert r.status_code == 200
```

- [ ] **Step 2: Run tests to verify they fail**

Run: `.venv/bin/pytest tests/test_api.py -v`
Expected: FAIL with `ModuleNotFoundError: No module named 'app.main'` (and conftest import breaks — the `client` fixture import of `app.main` fails at collection for ALL test files now; that's expected until this task completes).

- [ ] **Step 3: Write the implementation**

`app/main.py`:
```python
from __future__ import annotations

from pathlib import Path

from fastapi import FastAPI, File, HTTPException, UploadFile
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from . import config
from .storage import Storage
from .tools import TOOLS, ToolError


def create_app(storage_root: Path | None = None) -> FastAPI:
    storage = Storage(storage_root or config.DATA_DIR)
    app = FastAPI(title="pdf-studio")

    @app.post("/api/upload")
    async def upload(file: UploadFile = File(...)):
        data = await file.read()
        if not data:
            raise HTTPException(400, "Empty file")
        rec = storage.save_upload(file.filename or "unnamed", data)
        return {"file": {"id": rec.id, "name": rec.name, "size": rec.size}}

    @app.post("/api/process/{tool_id}")
    async def process(tool_id: str, body: dict):
        spec = TOOLS.get(tool_id)
        if spec is None:
            raise HTTPException(404, f"Unknown tool: {tool_id}")
        file_ids = body.get("file_ids", [])
        if not file_ids:
            raise HTTPException(422, "No files provided")
        records = [storage.get_upload(fid) for fid in file_ids]
        if any(rec is None for rec in records):
            raise HTTPException(404, "One or more files not found")
        try:
            out_paths = spec.handler(
                [rec.path for rec in records],
                body.get("options", {}),
                storage.outputs_dir,
            )
        except ToolError as exc:
            raise HTTPException(exc.status, str(exc))
        results = []
        for p in out_paths:
            rec = storage.register_output(p, p.name)
            results.append({"file_id": rec.id, "name": rec.name, "size": rec.size})
        return {"files": results}

    @app.get("/api/download/{file_id}")
    async def download(file_id: str):
        rec = storage.get_output(file_id)
        if rec is None:
            raise HTTPException(404, "File not found or expired")
        return FileResponse(rec.path, filename=rec.name)

    storage.sweep(config.CLEANUP_AGE_SECONDS)
    app.mount("/", StaticFiles(directory=str(config.STATIC_DIR), html=True), name="static")
    return app


app = create_app()
```

Note: `create_app` mounts `app/static` which must exist — Task 11 creates it. For Task 10's tests to pass, create an empty `app/static/index.html` placeholder first:

```bash
mkdir -p app/static && echo "<h1>pdf-studio</h1>" > app/static/index.html
```

- [ ] **Step 4: Run tests to verify they pass**

Run: `.venv/bin/pytest tests/ -v`
Expected: all tests pass (word→pdf may skip). The previously-blocked conftest `client` fixture now works; Task 2–9 tests keep passing.

- [ ] **Step 5: Commit**

```bash
git add app/main.py tests/test_api.py app/static/index.html
git commit -m "feat: add FastAPI app with upload/process/download API"
```

---

### Task 11: Frontend (homepage, tool pages, result page)

**Files:**
- Create: `app/static/index.html`
- Create: `app/static/tool.html`
- Create: `app/static/result.html`
- Create: `app/static/css/style.css`
- Create: `app/static/js/tool-config.js`
- Create: `app/static/js/common.js`
- Create: `app/static/js/process.js`
- Create: `README.md`

**Interfaces:**
- Consumes: API from Task 10; `ToolSpec` metadata mirrored in `tool-config.js` (option names must match backend option names exactly).
- Produces: the full static site. No tests (manual smoke check).

- [ ] **Step 1: Write `js/tool-config.js`**

```js
const TOOLS = [
  { id: "merge", title: "Merge PDF", icon: "🔗", desc: "Combine PDFs in the order you want", accepts: ".pdf", multiple: true, options: [] },
  { id: "split", title: "Split PDF", icon: "✂️", desc: "Split PDF into every page or a page range", accepts: ".pdf", multiple: false, options: [
    { name: "mode", label: "Mode", kind: "select", values: [["all", "Every page"], ["range", "Page range"]], default: "all" },
    { name: "range", label: "Page range", kind: "text", placeholder: "e.g. 2-5", depends: "mode=range" },
  ]},
  { id: "compress", title: "Compress PDF", icon: "🗜️", desc: "Reduce PDF file size", accepts: ".pdf", multiple: false, options: [
    { name: "level", label: "Level", kind: "select", values: [["low", "Low"], ["medium", "Medium"], ["high", "High"]], default: "medium" },
  ]},
  { id: "rotate", title: "Rotate PDF", icon: "🔄", desc: "Rotate pages by 90°, 180° or 270°", accepts: ".pdf", multiple: false, options: [
    { name: "angle", label: "Angle", kind: "select", values: [["90", "90° clockwise"], ["180", "180°"], ["270", "270°"]], default: "90" },
  ]},
  { id: "unlock", title: "Unlock PDF", icon: "🔓", desc: "Remove password protection", accepts: ".pdf", multiple: false, options: [
    { name: "password", label: "Password", kind: "password", placeholder: "File password", default: "" },
  ]},
  { id: "jpg-to-pdf", title: "JPG to PDF", icon: "🖼️", desc: "Turn images into a PDF document", accepts: ".jpg,.jpeg,.png,.webp", multiple: true, options: [] },
  { id: "pdf-to-jpg", title: "PDF to JPG", icon: "📷", desc: "Convert PDF pages to JPG images", accepts: ".pdf", multiple: false, options: [
    { name: "dpi", label: "Quality", kind: "select", values: [["100", "Low (100 dpi)"], ["150", "Medium (150 dpi)"], ["300", "High (300 dpi)"]], default: "150" },
    { name: "mode", label: "Pages", kind: "select", values: [["all", "All pages"], ["range", "Page range"]], default: "all" },
    { name: "range", label: "Page range", kind: "text", placeholder: "e.g. 2-5", depends: "mode=range" },
  ]},
  { id: "word-to-pdf", title: "Word to PDF", icon: "📄", desc: "Convert Word documents to PDF", accepts: ".docx", multiple: false, options: [] },
  { id: "pdf-to-word", title: "PDF to Word", icon: "✍️", desc: "Convert PDF to an editable Word document", accepts: ".pdf", multiple: false, options: [] },
];
```

- [ ] **Step 2: Write `js/common.js`**

```js
function formatBytes(bytes) {
  if (bytes === 0) return "0 B";
  const units = ["B", "KB", "MB", "GB"];
  const i = Math.floor(Math.log(bytes) / Math.log(1024));
  return (bytes / Math.pow(1024, i)).toFixed(1) + " " + units[i];
}

function toast(message, isError = false) {
  const el = document.createElement("div");
  el.className = "toast" + (isError ? " toast-error" : "");
  el.textContent = message;
  document.body.appendChild(el);
  setTimeout(() => el.classList.add("show"), 10);
  setTimeout(() => {
    el.classList.remove("show");
    setTimeout(() => el.remove(), 300);
  }, 3500);
}

async function fetchJSON(url, options) {
  const res = await fetch(url, options);
  let data = null;
  try { data = await res.json(); } catch (_) {}
  if (!res.ok) {
    const msg = (data && data.detail) ? data.detail : "Something went wrong";
    throw new Error(msg);
  }
  return data;
}

async function uploadFiles(files) {
  const results = [];
  for (const file of files) {
    const form = new FormData();
    form.append("file", file);
    const data = await fetchJSON("/api/upload", { method: "POST", body: form });
    results.push({ file_id: data.file.id, name: data.file.name, size: data.file.size, file });
  }
  return results;
}

async function processFiles(toolId, uploaded, options) {
  return fetchJSON("/api/process/" + toolId, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ file_ids: uploaded.map(u => u.file_id), options }),
  });
}
```

- [ ] **Step 3: Write `index.html` and `tool.html` and `result.html`**

`app/static/index.html`:
```html
<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>pdf-studio — PDF tools, locally</title>
  <link rel="stylesheet" href="/css/style.css">
</head>
<body>
  <header class="topbar">
    <a class="logo" href="/">📄 pdf-studio</a>
    <span class="tagline">All tools run on your machine</span>
  </header>
  <main>
    <h1 class="hero-title">The best PDF tools you already own</h1>
    <p class="hero-sub">Every tool keeps your files on your computer. Nothing is uploaded.</p>
    <div id="tool-grid" class="tool-grid"></div>
  </main>
  <footer class="footer">
    <p>Local PDF tools — merge, split, compress, rotate, unlock, convert.</p>
  </footer>
  <script src="/js/tool-config.js"></script>
  <script>
    const grid = document.getElementById("tool-grid");
    for (const t of TOOLS) {
      const card = document.createElement("a");
      card.className = "tool-card";
      card.href = "/tool.html?tool=" + t.id;
      card.innerHTML =
        '<div class="tool-icon">' + t.icon + "</div>" +
        '<h3 class="tool-title">' + t.title + "</h3>" +
        '<p class="tool-desc">' + t.desc + "</p>";
      grid.appendChild(card);
    }
  </script>
</body>
</html>
```

`app/static/tool.html`:
```html
<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>pdf-studio</title>
  <link rel="stylesheet" href="/css/style.css">
</head>
<body>
  <header class="topbar">
    <a class="logo" href="/">📄 pdf-studio</a>
    <a class="back-link" href="/">← All tools</a>
  </header>
  <main class="tool-main">
    <div id="tool-head" class="tool-head"></div>
    <div id="dropzone" class="dropzone" tabindex="0">
      <div class="dz-icon">📂</div>
      <p><strong>Click or drag files here</strong></p>
      <p class="dz-hint" id="dz-hint">Drop files to process them locally</p>
      <input id="file-input" type="file" multiple hidden>
    </div>
    <div id="file-list" class="file-list"></div>
    <div id="options" class="options"></div>
    <button id="process-btn" class="process-btn" disabled>Process files</button>
  </main>
  <div id="overlay" class="overlay hidden">
    <div class="spinner"></div>
    <p>Processing…</p>
  </div>
  <script src="/js/tool-config.js"></script>
  <script src="/js/common.js"></script>
  <script src="/js/process.js"></script>
</body>
</html>
```

`app/static/result.html`:
```html
<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>pdf-studio — done</title>
  <link rel="stylesheet" href="/css/style.css">
</head>
<body>
  <header class="topbar">
    <a class="logo" href="/">📄 pdf-studio</a>
    <a class="back-link" href="/">← All tools</a>
  </header>
  <main class="result-main">
    <div class="result-box">
      <div class="result-icon">✅</div>
      <h1 id="result-title" class="hero-title">Done!</h1>
      <div id="downloads" class="downloads"></div>
      <a id="again-link" class="back-link" href="#">Process another file</a>
    </div>
  </main>
  <script>
    const params = new URLSearchParams(location.search);
    const tool = params.get("tool");
    const files = JSON.parse(decodeURIComponent(params.get("files") || "[]"));
    const dl = document.getElementById("downloads");
    files.forEach(f => {
      const a = document.createElement("a");
      a.className = "download-btn";
      a.href = "/api/download/" + f.file_id;
      a.textContent = "⬇ Download " + f.name;
      dl.appendChild(a);
    });
    if (files.length > 1) {
      document.getElementById("result-title").textContent = files.length + " files ready";
    }
    document.getElementById("again-link").href = "/tool.html?tool=" + tool;
  </script>
</body>
</html>
```

- [ ] **Step 4: Write `js/process.js`**

```js
const params = new URLSearchParams(location.search);
const toolId = params.get("tool") || "merge";
const tool = TOOLS.find(t => t.id === toolId) || TOOLS[0];

document.title = tool.title + " — pdf-studio";
document.getElementById("tool-head").innerHTML =
  '<h1 class="hero-title">' + tool.icon + " " + tool.title + "</h1>" +
  '<p class="hero-sub">' + tool.desc + "</p>";
document.getElementById("dz-hint").textContent =
  "Drop " + (tool.multiple ? "one or more files" : "a file") + " to process it locally";

const input = document.getElementById("file-input");
input.accept = tool.accepts;
input.multiple = tool.multiple;

const dropzone = document.getElementById("dropzone");
const fileListEl = document.getElementById("file-list");
const processBtn = document.getElementById("process-btn");
let selected = [];

dropzone.addEventListener("click", () => input.click());
dropzone.addEventListener("dragover", e => { e.preventDefault(); dropzone.classList.add("drag"); });
dropzone.addEventListener("dragleave", () => dropzone.classList.remove("drag"));
dropzone.addEventListener("drop", e => {
  e.preventDefault();
  dropzone.classList.remove("drag");
  addFiles(Array.from(e.dataTransfer.files));
});
input.addEventListener("change", () => { addFiles(Array.from(input.files)); input.value = ""; });

function addFiles(files) {
  const accepted = files.filter(f => f.name.toLowerCase().endsWith("." + tool.accepts.split(",")[0].replace(".", "")));
  if (accepted.length === 0) {
    toast("No supported files — expected " + tool.accepts, true);
    return;
  }
  const next = tool.multiple ? selected.concat(accepted) : [accepted[0]];
  selected = next;
  renderFileList();
}

function renderFileList() {
  fileListEl.innerHTML = "";
  selected.forEach((f, i) => {
    const row = document.createElement("div");
    row.className = "file-row";
    row.innerHTML =
      '<span class="file-name">' + f.name + "</span>" +
      '<span class="file-size">' + formatBytes(f.size) + "</span>" +
      '<button class="file-remove" data-i="' + i + '">✕</button>';
    fileListEl.appendChild(row);
  });
  processBtn.disabled = selected.length === 0;
  document.querySelectorAll(".file-remove").forEach(btn => {
    btn.addEventListener("click", () => {
      selected.splice(Number(btn.dataset.i), 1);
      renderFileList();
    });
  });
}

const optionsEl = document.getElementById("options");
if (tool.options.length) {
  optionsEl.innerHTML = tool.options.map(o => {
    if (o.kind === "select") {
      return '<div class="option" data-name="' + o.name + '">' +
        '<label>' + o.label + '</label><select id="opt-' + o.name + '">' +
        o.values.map(v => '<option value="' + v[0] + '"' + (v[0] === o.default ? " selected" : "") + ">" + v[1] + "</option>").join("") +
        "</select></div>";
    }
    return '<div class="option" data-name="' + o.name + '"' + (o.depends ? ' data-depends="' + o.depends + '"' : "") + ">" +
      "<label>" + o.label + '</label><input id="opt-' + o.name + '" type="' + (o.kind === "password" ? "password" : "text") + '" placeholder="' + (o.placeholder || "") + '"></div>';
  }).join("");
}

function syncDepends() {
  document.querySelectorAll("[data-depends]").forEach(el => {
    const [depName, depValue] = el.dataset.depends.split("=");
    const depSel = document.getElementById("opt-" + depName);
    const show = depSel && depSel.value === depValue;
    el.style.display = show ? "" : "none";
    if (!show) el.querySelector("input").value = "";
  });
}
document.querySelectorAll("select").forEach(s => s.addEventListener("change", syncDepends));
syncDepends();

processBtn.addEventListener("click", async () => {
  const options = {};
  tool.options.forEach(o => {
    const el = document.getElementById("opt-" + o.name);
    if (el) options[o.name] = el.value;
  });
  const overlay = document.getElementById("overlay");
  overlay.classList.remove("hidden");
  try {
    const uploaded = await uploadFiles(selected);
    const result = await processFiles(toolId, uploaded, options);
    const files = result.files.map(f => ({ file_id: f.file_id, name: f.name }));
    location.href = "/result.html?tool=" + toolId + "&files=" + encodeURIComponent(JSON.stringify(files));
  } catch (err) {
    toast(err.message, true);
  } finally {
    overlay.classList.add("hidden");
  }
});
```

- [ ] **Step 5: Write `css/style.css`**

```css
:root {
  --orange: #ff6c00;
  --blue: #3b9fff;
  --ink: #222;
  --muted: #6b7280;
  --bg: #ffffff;
  --card: #f7f8fa;
  --border: #e5e7eb;
}
* { box-sizing: border-box; }
body {
  margin: 0;
  font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
  color: var(--ink);
  background: var(--bg);
  display: flex;
  flex-direction: column;
  min-height: 100vh;
}
.topbar {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 14px 28px;
  border-bottom: 1px solid var(--border);
}
.logo { font-size: 20px; font-weight: 800; color: var(--ink); text-decoration: none; }
.tagline { color: var(--muted); font-size: 13px; }
.back-link { color: var(--blue); text-decoration: none; font-size: 14px; }
main { flex: 1; max-width: 980px; margin: 0 auto; padding: 32px 20px; width: 100%; }
.hero-title { font-size: 34px; font-weight: 800; margin: 0 0 8px; }
.hero-sub { color: var(--muted); margin: 0 0 28px; font-size: 16px; }
.tool-grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(220px, 1fr));
  gap: 16px;
}
.tool-card {
  display: block;
  background: var(--card);
  border: 1px solid var(--border);
  border-radius: 12px;
  padding: 20px;
  text-decoration: none;
  color: var(--ink);
  transition: transform .12s ease, box-shadow .12s ease;
}
.tool-card:hover { transform: translateY(-3px); box-shadow: 0 6px 18px rgba(0,0,0,.08); }
.tool-icon { font-size: 30px; margin-bottom: 10px; }
.tool-title { font-size: 17px; font-weight: 700; margin: 0 0 6px; }
.tool-desc { color: var(--muted); font-size: 13px; margin: 0; line-height: 1.45; }
.tool-main { max-width: 720px; }
.dropzone {
  border: 2px dashed var(--blue);
  border-radius: 14px;
  background: #f4faff;
  padding: 44px 20px;
  text-align: center;
  cursor: pointer;
  transition: background .12s ease;
}
.dropzone.drag { background: #e3f0ff; }
.dz-icon { font-size: 40px; margin-bottom: 8px; }
.dz-hint { color: var(--muted); font-size: 14px; margin: 6px 0 0; }
.file-list { margin-top: 16px; }
.file-row {
  display: flex;
  align-items: center;
  gap: 12px;
  background: var(--card);
  border: 1px solid var(--border);
  border-radius: 10px;
  padding: 10px 14px;
  margin-bottom: 8px;
}
.file-name { flex: 1; font-size: 14px; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.file-size { color: var(--muted); font-size: 13px; }
.file-remove { border: none; background: none; color: var(--muted); cursor: pointer; font-size: 14px; }
.file-remove:hover { color: #e11d48; }
.options { margin-top: 20px; display: flex; flex-wrap: wrap; gap: 16px; }
.option label { display: block; font-size: 13px; color: var(--muted); margin-bottom: 5px; }
.option select, .option input {
  padding: 9px 12px;
  border: 1px solid var(--border);
  border-radius: 8px;
  font-size: 14px;
  min-width: 200px;
}
.process-btn {
  margin-top: 24px;
  background: var(--blue);
  color: #fff;
  border: none;
  border-radius: 10px;
  padding: 13px 34px;
  font-size: 16px;
  font-weight: 700;
  cursor: pointer;
}
.process-btn:hover { filter: brightness(1.06); }
.process-btn:disabled { opacity: .45; cursor: not-allowed; }
.overlay {
  position: fixed; inset: 0;
  background: rgba(255,255,255,.92);
  display: flex; flex-direction: column; align-items: center; justify-content: center;
  z-index: 50;
}
.overlay.hidden { display: none; }
.spinner {
  width: 44px; height: 44px;
  border: 4px solid var(--border);
  border-top-color: var(--blue);
  border-radius: 50%;
  animation: spin .8s linear infinite;
}
@keyframes spin { to { transform: rotate(360deg); } }
.toast {
  position: fixed; bottom: 24px; left: 50%; transform: translateX(-50%) translateY(20px);
  background: var(--ink); color: #fff; padding: 12px 22px; border-radius: 10px;
  font-size: 14px; opacity: 0; transition: all .3s ease; z-index: 60; max-width: 90vw;
}
.toast.show { opacity: 1; transform: translateX(-50%) translateY(0); }
.toast-error { background: #e11d48; }
.result-main { max-width: 560px; text-align: center; }
.result-box {
  background: var(--card); border: 1px solid var(--border);
  border-radius: 14px; padding: 40px 28px;
}
.result-icon { font-size: 44px; margin-bottom: 12px; }
.downloads { display: flex; flex-direction: column; gap: 10px; margin: 22px 0; }
.download-btn {
  background: var(--blue); color: #fff; text-decoration: none;
  padding: 12px 20px; border-radius: 10px; font-weight: 600;
}
.download-btn:hover { filter: brightness(1.06); }
.footer { text-align: center; color: var(--muted); font-size: 13px; padding: 24px; }
@media (max-width: 640px) {
  .tagline { display: none; }
  .hero-title { font-size: 26px; }
}
```

- [ ] **Step 6: Write `README.md`**

```markdown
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
```

- [ ] **Step 7: Smoke test manually**

Run: `.venv/bin/uvicorn app.main:app --reload`
Open http://127.0.0.1:8000 and verify:
- Homepage shows the 9 tool cards
- Merge: select 2 PDFs → download `merged.pdf`, page count = sum
- Split: all mode → N downloads
- Rotate/Compress/Unlock/JPG↔PDF/PDF→JPG behave (JPG↔PDF works without LibreOffice)
- Word→PDF shows the LibreOffice hint if not installed

- [ ] **Step 8: Commit**

```bash
git add app/static/ README.md
git commit -m "feat: add frontend pages and styles, README"
```

---

## Self-Review Notes

- Spec coverage: all 9 tools present (Tasks 4–9), API + cleanup (Task 10), frontend incl. result page and dropzone (Task 11), LibreOffice detection (Task 3), error handling via ToolError → 422/503, tests per tool.
- Deviations from spec, deliberately simplified:
  - pdf2image/poppler replaced with PyMuPDF (fitz) — no external binary, keeps the Windows/macOS promise.
  - Result page downloads files individually instead of job_id + single file; `POST /api/process` returns `{files: [...]}`.
  - Rotate supports angle only (270° = counter-clockwise; no separate direction option).
  - Compress uses pikepdf re-save at 3 levels (no Ghostscript).
- Type consistency: handler signature `(files: list[Path], options: dict, out_dir: Path) -> list[Path]` used identically in all 9 modules, the registry, and `main.py`. Option names in `tool-config.js` match backend `OptionSpec` names exactly (mode/range/angle/password/dpi/level).
