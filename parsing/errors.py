class ParseError(Exception):
    """Error raised when a map file is invalid."""

    def __init__(self, line_nb: int | None, msg: str) -> None:
        """Build the message, with the line number when there is one."""
        if line_nb is None:
            super().__init__(f"Parse error: {msg}")
        else:
            super().__init__(f"Parse error: line {line_nb}: {msg}")
