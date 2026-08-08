from pdf2docx import Converter

from . import ToolError, ToolSpec


def run(files: list, options: dict, out_dir) -> list:
    out = out_dir / "output.docx"
    cv = None
    try:
        cv = Converter(str(files[0]))
        cv.convert(str(out))
    except Exception as exc:
        raise ToolError(f"PDF to Word failed: {exc}", status=500)
    finally:
        if cv is not None:
            cv.close()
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
