from pypdf import PdfReader, PdfWriter

from . import OptionSpec, ToolError, ToolSpec
from .ranges import parse_range


def run(files: list, options: dict, out_dir) -> list:
    reader = PdfReader(str(files[0]))
    total = len(reader.pages)
    mode = options.get("mode", "all")
    if mode == "all":
        ranges = [(i, i) for i in range(1, total + 1)]
    else:
        range_spec = str(options.get("range", "") or "").strip()
        if not range_spec:
            raise ToolError("Page range is required in range mode")
        ranges = [parse_range(range_spec, total)]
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
