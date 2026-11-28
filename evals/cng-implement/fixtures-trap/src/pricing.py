from src.money import format_minor


def total_minor(base_minor: int, days: int, rate_bp: int = 0) -> int:
    return base_minor * days
