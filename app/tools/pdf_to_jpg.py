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
    try:
        doc = fitz.open(str(files[0]))
    except Exception:
        raise ToolError(f"Cannot read PDF: {files[0].name}")
    try:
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
    finally:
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
