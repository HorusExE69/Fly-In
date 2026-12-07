class ParseError(Exception):
    def __init__(self, line_nb: int, msg: str) -> None:
        super().__init__(f"ParseError: Line {line_nb}: {msg}")