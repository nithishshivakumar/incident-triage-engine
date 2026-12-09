import re
from dataclasses import dataclass
from typing import List


@dataclass
class RunbookChunk:
    section_heading: str
    content: str


def chunk_markdown_runbook(markdown_text: str, max_chars: int = 1200) -> List[RunbookChunk]:
    """Splits a Markdown runbook by headings while keeping logical sections intact."""
    # (?m) enables multiline mode; (?=...) splits right before #, ##, or ### without deleting them
    sections = re.split(r"(?m)^(?=#{1,3}\s)", markdown_text.strip())
    chunks: List[RunbookChunk] = []

    for section in sections:
        section = section.strip()
        if not section:
            continue

        lines = section.splitlines()
        if lines[0].startswith("#"):
            heading = lines[0].lstrip("#").strip()
            body = "\n".join(lines[1:]).strip()
        else:
            heading = "General"
            body = section

        if not body:
            continue

        # Keep the whole section as one chunk if it fits within max_chars
        if len(body) <= max_chars:
            chunks.append(RunbookChunk(section_heading=heading, content=body))
        else:
            # Otherwise, split cleanly on blank lines (paragraphs)
            paragraphs = body.split("\n\n")
            current_buf = ""
            for para in paragraphs:
                if len(current_buf) + len(para) + 2 <= max_chars:
                    current_buf = f"{current_buf}\n\n{para}".strip()
                else:
                    if current_buf:
                        chunks.append(RunbookChunk(section_heading=heading, content=current_buf))
                    current_buf = para
            if current_buf:
                chunks.append(RunbookChunk(section_heading=heading, content=current_buf))

    return chunks