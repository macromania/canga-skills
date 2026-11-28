"""Export report rows."""


def to_pdf(rows: list[dict]) -> bytes:
    """Render rows as a minimal PDF-like document, one line per row."""
    lines = ["%PDF-fake"] + [", ".join(f"{key}={value}" for key, value in row.items()) for row in rows]
    return "\n".join(lines).encode()
