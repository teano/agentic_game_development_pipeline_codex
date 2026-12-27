#!/usr/bin/env python3
"""Find short, numbered excerpts in a UTF-8 evidence note. This tool is read-only.

Run with Python 3.10+ and -X utf8 on Windows. The default is three recent
matching lines per literal, in file order. A match can be part of a word.
Excerpts help locate the evidence. They do not determine validity or approval.
"""
import argparse
from collections import deque
from pathlib import Path


def fragment(line: str, folded: str, offset: int, length: int, radius: int) -> str:
    """Map the case-folded match back to the original text, including ß etc."""
    if len(line) == len(folded):
        first, end = offset, offset + length
    else:
        pos = 0
        first = None
        for index, char in enumerate(line):
            pos += len(char.casefold())
            if first is None and pos > offset:
                first = index
            if pos >= offset + length:
                end = index + 1
                break
    left = max(0, first - radius)
    right = end + radius
    return ("…" if left else "") + line[left:right] + ("…" if right < len(line) else "")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("file", type=Path)
    parser.add_argument("terms", nargs="*", help="case-insensitive literal phrases")
    parser.add_argument("--radius", type=int, default=142, help="characters on each side")
    parser.add_argument("--limit", type=int, default=3, help="matching rows per phrase")
    parser.add_argument("--lines", type=int, nargs="+", default=[], help="one-based rows to print in full")
    parser.add_argument("--head", action="store_true", help="use first matches instead of last")
    parser.add_argument("--outline", action="store_true", help="include lines starting with #")
    args = parser.parse_args()
    if args.radius < 0 or args.limit < 1:
        parser.error("radius must be non-negative and limit must be positive")
    if not (args.terms or args.outline or args.lines) or any(not term for term in args.terms):
        parser.error("supply a non-empty literal, --outline, or --lines")
    if not args.file.is_file():
        parser.error("a readable file is required")
    requested = set(args.lines)
    selected, headings = {}, []
    needles = dict.fromkeys(term.casefold() for term in args.terms)
    hits = {key: deque() for key in needles}
    totals = dict.fromkeys(needles, 0)
    try:
        with args.file.open(encoding="utf-8-sig") as source:
            lines = (line for raw in source for line in raw.splitlines())
            for index, line in enumerate(lines, 1):
                if index in requested:
                    selected[index] = line
                if args.outline and line.startswith("#"):
                    headings.append((index, line[:100]))
                if not needles:
                    continue
                folded = line.casefold()
                for needle in needles:
                    pos = folded.find(needle)
                    if pos < 0:
                        continue
                    totals[needle] += 1
                    keep = hits[needle]
                    if len(keep) == args.limit:
                        if args.head:
                            continue
                        keep.popleft()
                    keep.append((index, fragment(line, folded, pos, len(needle), args.radius)))
    except (OSError, UnicodeError) as error:
        parser.error(str(error))
    if requested.difference(selected):
        parser.error("line out of range")
    for index, text in headings:
        print(index, text)
    for term in args.terms:
        needle = term.casefold()
        print(term, f"({totals[needle]})")
        for index, text in hits[needle]:
            print(index, text)
    for index in args.lines:
        print(index, selected[index])


if __name__ == "__main__":
    main()
