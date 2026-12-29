"""Text wrapping that fits a pixel width, for Japanese and English.

English wraps at word boundaries; Japanese (no spaces) wraps per
character. Long single words are hard-split. This keeps button labels
inside their rect in both languages (English runs ~1.5x longer).
"""
from __future__ import annotations


def wrap_text(text: str, measure, max_width: int) -> list[str]:
    if not text:
        return [""]
    lines: list[str] = []
    for paragraph in text.split("\n"):
        tokens = paragraph.split(" ") if " " in paragraph else list(paragraph)
        joiner = " " if " " in paragraph else ""
        current = ""
        for token in tokens:
            candidate = token if not current else current + joiner + token
            if measure(candidate) <= max_width:
                current = candidate
                continue
            if current:
                lines.append(current)
            # Hard-split a token wider than the box.
            while measure(token) > max_width and len(token) > 1:
                cut = len(token)
                while cut > 1 and measure(token[:cut]) > max_width:
                    cut -= 1
                lines.append(token[:cut])
                token = token[cut:]
            current = token
        lines.append(current)
    return lines


def fit_lines(text: str, measure, max_width: int, max_lines: int) -> list[str]:
    lines = wrap_text(text, measure, max_width)
    if len(lines) <= max_lines:
        return lines
    lines = lines[:max_lines]
    last = lines[-1]
    while last and measure(last + "…") > max_width:
        last = last[:-1]
    lines[-1] = last + "…"
    return lines
