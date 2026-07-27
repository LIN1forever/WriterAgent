def heading(text: str, level: int = 1) -> str:
    return f"{'#' * level} {text}\n"


def bold(text: str) -> str:
    return f"**{text}**"


def italic(text: str) -> str:
    return f"*{text}*"


def bullet(text: str, indent: int = 0) -> str:
    return f"{'  ' * indent}- {text}\n"


def numbered(index: int, text: str, indent: int = 0) -> str:
    return f"{'  ' * indent}{index}. {text}\n"


def code_block(code: str, language: str = "") -> str:
    return f"```{language}\n{code}\n```\n"


def inline_code(text: str) -> str:
    return f"`{text}`"


def blockquote(text: str) -> str:
    return f"> {text}\n"


def horizontal_rule() -> str:
    return "\n---\n"


def table(headers: list[str], rows: list[list[str]]) -> str:
    sep = "|" + "|".join("---" for _ in headers) + "|\n"
    header_line = "|" + "|".join(headers) + "|\n"
    body = ""
    for row in rows:
        body += "|" + "|".join(row) + "|\n"
    return header_line + sep + body


def link(text: str, url: str) -> str:
    return f"[{text}]({url})"
