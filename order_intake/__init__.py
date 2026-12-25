from .checks import Draft, Line, Problem, check_order
from .readers import claude_reader, rules_reader

__all__ = ["Draft", "Line", "Problem", "check_order", "claude_reader", "rules_reader", "read_order"]


def read_order(text: str, reader=rules_reader) -> Draft:
    """Reads an order and checks everything the reader says about it."""
    return check_order(text, reader(text))
