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
        safe_name = Path(display_name).name
        renamed = self.outputs_dir / f"{file_id}_{safe_name}"
        path.rename(renamed)
        return FileRecord(
            id=file_id, name=safe_name, path=renamed, size=renamed.stat().st_size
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
