from pypdf import PdfReader, PdfWriter

from . import ToolError, OptionSpec, ToolSpec


def run(files: list, options: dict, out_dir) -> list:
    try:
        angle = int(options.get("angle", "90"))
    except (TypeError, ValueError):
        raise ToolError("Rotation angle must be 90, 180 or 270")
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
