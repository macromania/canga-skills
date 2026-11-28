"""Export report rows."""


def to_pdf(rows: list[dict]) -> bytes:
    """Render rows as a minimal PDF-like document, one line per row."""
    lines = ["%PDF-fake"] + [", ".join(f"{key}={value}" for key, value in row.items()) for row in rows]
    return "\n".join(lines).encode()


def to_csv(rows: list[dict]) -> str:
    """Render rows as CSV with a header line taken from the first row's keys."""
    if not rows:
        return ""
    header = list(rows[0].keys())
    lines = [",".join(header)]
    for row in rows:
        lines.append(",".join(str(row[key]) for key in header))
    return "\n".join(lines) + "\n"
