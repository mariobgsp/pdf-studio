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
