"""Render a report as PDF text."""


def to_pdf(rows):
    return "\n".join(" ".join(map(str, row)) for row in rows)
