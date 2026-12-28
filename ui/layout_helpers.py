def responsive_columns(
    width: int,
    card_width: int = 205,
    spacing: int = 12,
    horizontal_margins: int = 24,
    min_columns: int = 1,
    max_columns: int = 4,
) -> int:
    """Return a column count that fits without requiring horizontal scrolling."""
    available = max(0, int(width) - int(horizontal_margins))
    raw = max(1, (available + spacing) // (card_width + spacing))
    return max(min_columns, min(max_columns, int(raw)))
