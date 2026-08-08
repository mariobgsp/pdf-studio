from PIL import Image

from . import ToolError, ToolSpec


def run(files: list, options: dict, out_dir) -> list:
    if not files:
        raise ToolError("No images provided")
    images = []
    for f in files:
        try:
            im = Image.open(f)
            im.load()
        except Exception:
            raise ToolError(f"Cannot read image: {f.name}")
        if im.mode in ("RGBA", "LA", "P"):
            im = im.convert("RGB")
        images.append(im)
    out = out_dir / "images.pdf"
    images[0].save(
        out,
        "PDF",
        resolution=150,
        save_all=True,
        append_images=images[1:],
    )
    return [out]


SPEC = ToolSpec(
    id="jpg-to-pdf",
    title="JPG to PDF",
    accepts=("jpg", "jpeg", "png", "webp"),
    multiple=True,
    handler=run,
)
