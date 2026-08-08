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
