"""Check Miwl's plain-text quotations without opening the original source files."""

from __future__ import annotations

import re
from array import array
from collections import defaultdict
from collections.abc import Iterator
from dataclasses import asdict, dataclass
from threading import Event
from typing import Any

from miwl2.documents import DocumentError, DocumentIndex, citation_name

_HASH = "Imported snapshot SHA-256: "
_SOURCE = re.compile(r"Source: (.+) · lines ([1-9][0-9]{0,6})–([1-9][0-9]{0,6})")
_DIGEST = re.compile(r"[0-9a-f]{64}")


def quotation_block(name: str, first: int, last: int, digest: str, text: str) -> str:
    quoted = "".join("> " + line for line in text.splitlines(keepends=True))
    source = f"Source: {citation_name(name)} · lines {first}–{last}"
    return f"\n\n{quoted}\n\n{source}\n{_HASH}{digest}\n\n"


@dataclass
class Quote:
    name: str
    first: int
    last: int
    digest: str
    text: str
    start: int
    end: int
    status: str = "incomplete"
    excerpt: str = ""
    draft_mark: list[int] | None = None
    source_mark: list[int] | None = None


def _units(text: str) -> int:
    return len(text.encode("utf-16-le")) // 2


def _blocks(draft: str) -> Iterator[Quote]:
    # Qt text positions count UTF-16 code units, including both halves of an emoji.
    lines = draft.split("\n")
    offsets = [0]
    for line in lines:
        offsets.append(offsets[-1] + _units(line) + 1)
    lines = [line.removesuffix("\r") for line in lines]
    i = 0
    while i < len(lines):
        line = lines[i]
        has_source = line.startswith("Source: ") and " · lines " in line
        if not has_source and not line.startswith(_HASH.rstrip()):
            i += 1
            continue

        marker = i
        source = _SOURCE.fullmatch(line)
        if has_source:
            i += 1
        digest = ""
        if i < len(lines) and lines[i].startswith(_HASH.rstrip()):
            digest = lines[i].removeprefix(_HASH)
            i += 1

        # The formatter adds a blank line. A second means the quoted text ended in LF.
        begin = marker
        while begin and not lines[begin - 1]:
            begin -= 1
        gap = marker - begin
        end = begin
        while begin and lines[begin - 1].startswith("> "):
            begin -= 1
        text = "\n".join(part[2:] for part in lines[begin:end])
        if text and gap == 2:
            text += "\n"
        quote = Quote(
            source[1] if source else "",
            int(source[2]) if source else 0,
            int(source[3]) if source else 0,
            digest if _DIGEST.fullmatch(digest) else "",
            text,
            offsets[begin if begin < end else marker],
            offsets[end if begin < end else i] - 1,
        )
        if source and quote.digest and quote.first <= quote.last and text and gap in (1, 2):
            quote.status = "unavailable"
        yield quote


def _mark_difference(quote: Quote, cited: str, offset: int) -> None:
    """Focus the span between common words, without guessing a replacement."""
    if not cited or max(len(quote.text), len(cited)) > 1600:
        return
    draft, source = (re.findall(r"\s+|\S+", value) for value in (quote.text, cited))
    left, right = 0, 0
    for a, b in zip(draft, source, strict=False):
        if a != b:
            break
        left += 1
    for a, b in zip(reversed(draft[left:]), reversed(source[left:]), strict=False):
        if a != b:
            break
        right += 1
    if left + right == 0:
        return
    start = _units("".join(draft[:left]))
    draft_end = _units("".join(draft[: len(draft) - right]))
    source_end = _units("".join(source[: len(source) - right]))
    quote.draft_mark = [start, draft_end]
    quote.source_mark = [offset + start, offset + source_end]


def _compare(quote: Quote, text: str, starts: array[int]) -> None:
    quote.status = "different"
    if quote.last > len(starts):
        return
    start = starts[quote.first - 1]
    end = starts[quote.last] if quote.last < len(starts) else len(text)
    # A partial first or last line is valid. A hit on a different line is not.
    found = text.find(quote.text, start, end)
    if (
        found >= 0
        and (quote.first == len(starts) or found < starts[quote.first])
        and quote.first + quote.text[:-1].count("\n") == quote.last
    ):
        quote.status = "matched"
        start, end = found, found + len(quote.text)
    # Limit surrounding text even when a long source contains no newlines.
    left, right = max(0, start - 180), min(len(text), start + 1600, end + 180)
    prefix = ("…" if left else "") + text[left:start]
    quote.excerpt = prefix + text[start:right] + ("…" if right < len(text) else "")
    offset = _units(prefix)
    if quote.status == "matched":
        quote.source_mark = [offset, offset + _units(quote.text)]
    elif end <= right:
        cited = text[start:end]
        if not quote.text.endswith("\n"):
            cited = cited.removesuffix("\n")
        _mark_difference(quote, cited, offset)


def review_draft(index: DocumentIndex, draft: str, cancel: Event) -> list[dict[str, Any]]:
    """Group repeated references so each cited snapshot is read at most once."""
    quotes: list[Quote] = []
    pending: dict[tuple[str, str], list[Quote]] = defaultdict(list)
    for quote in _blocks(draft):
        if cancel.is_set():
            raise DocumentError("Quotation review stopped.")
        quotes.append(quote)
        if quote.status == "unavailable":
            pending[quote.name, quote.digest].append(quote)
    if pending:
        for key, raw in index.cited_snapshots(set(pending), cancel):
            # The plain-text editor displays CRLF as LF. The digest covers the raw bytes.
            text = raw.replace("\r\n", "\n")
            starts = array("I", [0])
            starts.extend(match.end() for match in re.finditer("\n", text))
            for quote in pending[key]:
                if cancel.is_set():
                    raise DocumentError("Quotation review stopped.")
                _compare(quote, text, starts)
    return [asdict(quote) for quote in quotes]
