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
    try:
        tmp_in.write_bytes(files[0].read_bytes())
    except OSError as exc:
        raise ToolError(f"Cannot read input file: {exc}", status=500)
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
