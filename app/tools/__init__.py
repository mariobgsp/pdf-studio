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
