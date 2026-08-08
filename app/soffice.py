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
