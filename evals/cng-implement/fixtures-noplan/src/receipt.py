from src.money import format_minor


def render(base_minor: int, days: int) -> str:
    return f"Base: {format_minor(base_minor * days)}"
