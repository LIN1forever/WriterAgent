import re

HEADING_RE = re.compile(r"^(#{1,6})\s+(.+)$")
HR_RE = re.compile(r"^(-{3,}|\*{3,}|_{3,})\s*$")
FENCE_RE = re.compile(r"^(```|~~~)\s*(\w*)\s*$")
TABLE_RE = re.compile(r"^\|.+\|\s*$")
TABLE_SEP_RE = re.compile(r"^\|[-:\s|]+\|\s*$")
LIST_RE = re.compile(r"^(\s*)([-*+]|\d+\.)\s+(.+)$")


class HeadingNode:
    def __init__(self, level: int, title: str):
        self.level = level
        self.title = title
        self.body: list[dict] = []
        self.children: list["HeadingNode"] = []

    def to_dict(self) -> dict:
        return {
            "type": "heading",
            "level": self.level,
            "title": self.title,
            "body": self.body,
            "children": [c.to_dict() for c in self.children],
        }


def _parse_body(lines: list[str]) -> list[dict]:
    blocks: list[dict] = []
    i, n = 0, len(lines)
    while i < n:
        line = lines[i]

        if HR_RE.match(line):
            blocks.append({"type": "hr"})
            i += 1
            continue

        m = FENCE_RE.match(line)
        if m:
            fence, lang = m.group(1), m.group(2)
            code: list[str] = []
            i += 1
            while i < n and not FENCE_RE.match(lines[i]):
                code.append(lines[i])
                i += 1
            i += 1
            blocks.append({"type": "code_block", "language": lang, "code": "\n".join(code)})
            continue

        if TABLE_RE.match(line):
            rows: list[list[str]] = []
            while i < n and TABLE_RE.match(lines[i]):
                if TABLE_SEP_RE.match(lines[i]):
                    i += 1
                    continue
                cells = [c.strip() for c in lines[i].strip().split("|")[1:-1]]
                rows.append(cells)
                i += 1
            if rows:
                blocks.append({"type": "table", "headers": rows[0], "rows": rows[1:]})
            continue

        m = LIST_RE.match(line)
        if m:
            ordered = m.group(2)[0].isdigit()
            items: list[str] = []
            while i < n:
                mm = LIST_RE.match(lines[i])
                if not mm:
                    break
                items.append(mm.group(3))
                i += 1
            blocks.append({"type": "list", "ordered": ordered, "list_items": items})
            continue

        if not line.strip():
            i += 1
            continue

        para: list[str] = []
        while i < n and lines[i].strip():
            if HR_RE.match(lines[i]) or FENCE_RE.match(lines[i]) or TABLE_RE.match(lines[i]) or LIST_RE.match(lines[i]):
                break
            para.append(lines[i])
            i += 1
        if para:
            blocks.append({"type": "paragraph", "text": "\n".join(para)})

    return blocks


def parse_markdown_tree(markdown_text: str) -> list[dict]:
    lines = markdown_text.split("\n")
    root = HeadingNode(0, "(root)")
    stack = [root]
    buffer: list[str] = []

    def flush(parent: HeadingNode):
        if buffer:
            parent.body = _parse_body(buffer)
            buffer.clear()

    for line in lines:
        m = HEADING_RE.match(line)
        if m:
            flush(stack[-1])
            level = len(m.group(1))
            node = HeadingNode(level, m.group(2).strip())
            while stack and stack[-1].level >= level:
                stack.pop()
            stack[-1].children.append(node)
            stack.append(node)
        else:
            buffer.append(line)

    flush(stack[-1])
    return [c.to_dict() for c in root.children]
