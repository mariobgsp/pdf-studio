import pikepdf

from . import OptionSpec, ToolError, ToolSpec


def run(files: list, options: dict, out_dir) -> list:
    level = options.get("level", "medium")
    if level not in ("low", "medium", "high"):
        raise ToolError("Compression level must be low, medium or high")
    src = pikepdf.open(str(files[0]))
    out = out_dir / "compressed.pdf"
    if level == "low":
        save_opts = dict(object_stream_mode=pikepdf.ObjectStreamMode.generate)
    elif level == "medium":
        save_opts = dict(
            object_stream_mode=pikepdf.ObjectStreamMode.generate,
            compress_streams=True,
        )
    else:
        save_opts = dict(
            object_stream_mode=pikepdf.ObjectStreamMode.generate,
            compress_streams=True,
            recompress_flate=True,
        )
    try:
        src.save(str(out), **save_opts)
    finally:
        src.close()
    return [out]


SPEC = ToolSpec(
    id="compress",
    title="Compress PDF",
    accepts=("pdf",),
    multiple=False,
    handler=run,
    options=(
        OptionSpec("level", "Level", "select", ("low", "medium", "high"), "medium"),
    ),
)
