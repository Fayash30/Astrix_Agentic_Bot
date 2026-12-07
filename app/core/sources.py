def source_filename(source: str | None) -> str:
    if not source:
        return "Private KB"

    return (
        str(source)
        .replace("\\", "/")
        .rstrip("/")
        .rsplit("/", 1)[-1]
        or "Private KB"
    )