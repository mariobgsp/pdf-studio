from . import ToolError


def parse_range(spec: str, total: int) -> tuple[int, int]:
    try:
        parts = spec.split("-")
        if len(parts) == 1:
            a = b = int(parts[0])
        elif len(parts) == 2:
            a, b = int(parts[0]), int(parts[1])
        else:
            raise ToolError(f"Invalid range: {spec}")
    except ValueError:
        raise ToolError(f"Invalid range: {spec}")
    if a < 1 or b > total or a > b:
        raise ToolError(f"Invalid range '{spec}' — document has {total} pages")
    return a, b
