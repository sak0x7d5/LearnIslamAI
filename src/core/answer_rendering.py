from __future__ import annotations

import html
import re
import unicodedata
from collections.abc import Mapping, Sequence
from typing import Literal, TypedDict, cast

from core.citations import CitationKind, CitationRecord, VerseText, quran_url
from core.message_utils import escape_model_markdown


AnswerBlockKind = Literal["markdown", "quran", "hadith"]


class AnswerBlock(TypedDict):
    """One ordered, safe-to-render part of a model answer.

    ``markdown`` text has model HTML escaped and may be rendered as native
    Markdown. Quran and Hadith text is plain component data; React must insert
    it as text, never as HTML.

    Everything after ``grading`` is display data taken from the retrieved
    record, never from the model: the model can only choose *which* record a
    card shows.
    """

    kind: AnswerBlockKind
    text: str
    title: str | None
    locator: str | None
    grading: str | None
    source: int | None
    url: str | None
    grade_class: str | None
    grade_label: str | None
    translation: str | None
    arabic: str | None
    verses: list[VerseText] | None
    context_before: list[VerseText]
    context_after: list[VerseText]


class SourceEntry(TypedDict):
    number: int
    kind: CitationKind
    title: str
    locator: str
    url: str | None


class RenderedAnswer(TypedDict):
    """Semantic blocks plus a persistence-friendly native-Markdown fallback."""

    blocks: list[AnswerBlock]
    sources: list[SourceEntry]
    fallback_markdown: str
    copy_text: str
    has_cards: bool


_TAG_TOKEN = re.compile(r"<[^<>]*>")
_TAGLIKE_START = re.compile(r"</?[A-Za-z]")
_OPEN_TAG = re.compile(
    r"<(?P<kind>quran|hadith)"
    r"(?:\s+ref\s*=\s*(?:\"(?P<double_ref>[^\"]*)\"|'(?P<single_ref>[^']*)'))?\s*>"
)
_CLOSE_TAG = re.compile(r"</(?P<kind>quran|hadith)\s*>")
# Reference-only citation: the model names a record and the code supplies its
# exact text. This keeps quotes verbatim and saves the model from spending
# output tokens retyping a verse or narration it has already been given.
_SELF_CLOSING_TAG = re.compile(
    r"<(?P<kind>quran|hadith)"
    r"\s+ref\s*=\s*(?:\"(?P<double_ref>[^\"]*)\"|'(?P<single_ref>[^']*)')\s*/>"
)
_SEMANTIC_TAG = re.compile(r"</?(?:quran|hadith)\b[^<>]*>", re.IGNORECASE)
_MARKDOWN_LITERAL = re.compile(r"([\\`*_[\]{}()#+.!|>~-])")
_TRUSTED_URL_PREFIXES = ("https://quran.com/", "https://sunnah.com/")
_CARD_SCAFFOLD_LINE = re.compile(r"[ \t]*(?:>[ \t]*)*(?:[-*+]|\d{1,9}[.)])?[ \t]*")


def _normalize_for_match(value: str) -> str:
    normalized = unicodedata.normalize("NFKC", value).casefold()
    words = "".join(character if character.isalnum() else " " for character in normalized)
    return " ".join(words.split())


def _safe_citation(record: Mapping[str, object]) -> CitationRecord | None:
    kind = record.get("kind")
    citation_id = record.get("id")
    text = record.get("text")
    title = record.get("title")
    locator = record.get("locator")
    grading = record.get("grading")
    if (
        kind not in ("quran", "hadith")
        or not isinstance(citation_id, str)
        or not isinstance(text, str)
        or not isinstance(title, str)
        or not isinstance(locator, str)
        or (grading is not None and not isinstance(grading, str))
    ):
        return None
    safe: CitationRecord = {
        "id": citation_id,
        "kind": cast(CitationKind, kind),
        "text": text,
        "title": title,
        "locator": locator,
        "grading": grading,
    }
    url = record.get("url")
    if isinstance(url, str) and url.startswith(_TRUSTED_URL_PREFIXES):
        safe["url"] = url
    for key in ("grade_class", "grade_label", "translation", "arabic"):
        value = record.get(key)
        if isinstance(value, str):
            safe[key] = value  # type: ignore[literal-required]
    for key in ("surah", "ayah"):
        value = record.get(key)
        if isinstance(value, int) and not isinstance(value, bool):
            safe[key] = value  # type: ignore[literal-required]
    for key in ("context_before", "context_after"):
        safe[key] = _safe_verses(record.get(key))  # type: ignore[literal-required]
    return safe


def _safe_verses(value: object) -> list[VerseText]:
    if not isinstance(value, Sequence) or isinstance(value, (str, bytes)):
        return []
    verses: list[VerseText] = []
    for item in value:
        if not isinstance(item, Mapping):
            continue
        number, text = item.get("number"), item.get("text")
        if isinstance(number, int) and isinstance(text, str) and text.strip():
            verse: VerseText = {"number": number, "text": text.strip()}
            arabic = item.get("arabic")
            if isinstance(arabic, str) and arabic.strip():
                verse["arabic"] = arabic.strip()
            verses.append(verse)
    return verses


def _current_citations(records: Sequence[CitationRecord]) -> list[CitationRecord]:
    safe: list[CitationRecord] = []
    seen: set[tuple[str, CitationKind]] = set()
    for record in records:
        if not isinstance(record, Mapping):
            continue
        citation = _safe_citation(record)
        if citation is None:
            continue
        key = (citation["id"], citation["kind"])
        if key in seen:
            continue
        seen.add(key)
        safe.append(citation)
    return safe


def _contains_excerpt(record: CitationRecord, excerpt: str) -> bool:
    normalized_excerpt = _normalize_for_match(excerpt)
    normalized_source = _normalize_for_match(record["text"])
    return bool(normalized_excerpt) and normalized_excerpt in normalized_source


def _match_citation(
    kind: CitationKind,
    excerpt: str,
    requested_ref: str | None,
    citations: Sequence[CitationRecord],
) -> CitationRecord | None:
    same_kind = [record for record in citations if record["kind"] == kind]
    if requested_ref:
        referenced = next(
            (record for record in same_kind if record["id"] == requested_ref),
            None,
        )
        if referenced is not None and _contains_excerpt(referenced, excerpt):
            return referenced

    matches = [record for record in same_kind if _contains_excerpt(record, excerpt)]
    return matches[0] if len(matches) == 1 else None


def _without_dangling_scaffold(text: str) -> str:
    """Drop a trailing list or quote marker that only introduced a card.

    Models routinely give each excerpt its own list item. A card is lifted out
    of the list into a block of its own, so the marker that introduced it would
    otherwise be left behind alone and render as an empty bullet.
    """
    head, separator, last_line = text.rpartition("\n")
    if not _CARD_SCAFFOLD_LINE.fullmatch(last_line):
        return text
    return head if separator else ""


def _empty_block(kind: AnswerBlockKind, text: str) -> AnswerBlock:
    return {
        "kind": kind,
        "text": text,
        "title": None,
        "locator": None,
        "grading": None,
        "source": None,
        "url": None,
        "grade_class": None,
        "grade_label": None,
        "translation": None,
        "arabic": None,
        "verses": None,
        "context_before": [],
        "context_after": [],
    }


def _markdown_block(text: str) -> AnswerBlock | None:
    safe_text = escape_model_markdown(text).strip()
    if not safe_text:
        return None
    return _empty_block("markdown", safe_text)


class _Card:
    """A parsed card plus the record ids behind it (kept server-side only)."""

    def __init__(
        self,
        block: AnswerBlock,
        ids: tuple[str, ...] = (),
        surah: int | None = None,
        whole: bool = False,
    ):
        self.block = block
        self.ids = ids
        self.surah = surah
        self.whole = whole


def _card_from_citation(
    kind: CitationKind,
    text: str,
    citation: CitationRecord | None,
    *,
    whole: bool,
) -> _Card:
    block = _empty_block(kind, text)
    if citation is None:
        return _Card(block)
    block.update(
        {
            "title": citation["title"],
            "locator": citation["locator"],
            "grading": citation["grading"],
            "url": citation.get("url"),
            "grade_class": citation.get("grade_class"),
            "grade_label": citation.get("grade_label"),
            "translation": citation.get("translation"),
            "context_before": citation.get("context_before", []),
            "context_after": citation.get("context_after", []),
        }
    )
    ayah = citation.get("ayah")
    if whole and kind == "quran" and isinstance(ayah, int):
        # Arabic is shown only for whole verses: an English excerpt cannot be
        # matched to the corresponding part of the Arabic text.
        block["arabic"] = citation.get("arabic")
        block["verses"] = [{"number": ayah, "text": text, "arabic": citation.get("arabic")}]
    return _Card(block, (citation["id"],), citation.get("surah"), whole)


def _find_by_ref(
    kind: CitationKind,
    reference: str | None,
    citations: Sequence[CitationRecord],
) -> CitationRecord | None:
    if not reference:
        return None
    return next(
        (r for r in citations if r["kind"] == kind and r["id"] == reference),
        None,
    )


def _parse_blocks(
    text: str,
    citations: Sequence[CitationRecord],
) -> list[AnswerBlock | _Card] | None:
    blocks: list[AnswerBlock | _Card] = []
    active: tuple[CitationKind, str | None, int] | None = None
    cursor = 0
    token_spans: list[tuple[int, int]] = []

    for token_match in _TAG_TOKEN.finditer(text):
        token_spans.append(token_match.span())
        token = token_match.group(0)
        opening = _OPEN_TAG.fullmatch(token)
        closing = _CLOSE_TAG.fullmatch(token)
        self_closing = _SELF_CLOSING_TAG.fullmatch(token)

        if self_closing is not None:
            if active is not None:
                return None
            prose = _markdown_block(_without_dangling_scaffold(text[cursor : token_match.start()]))
            if prose is not None:
                blocks.append(prose)
            kind = cast(CitationKind, self_closing.group("kind"))
            reference = self_closing.group("double_ref")
            if reference is None:
                reference = self_closing.group("single_ref")
            citation = _find_by_ref(kind, reference.strip(), citations)
            # An unknown ref has no trusted text to show, so it renders nothing
            # rather than an empty or invented card.
            if citation is not None:
                blocks.append(_card_from_citation(kind, citation["text"], citation, whole=True))
            cursor = token_match.end()
            continue

        if opening is not None:
            if active is not None:
                return None
            prose = _markdown_block(_without_dangling_scaffold(text[cursor : token_match.start()]))
            if prose is not None:
                blocks.append(prose)
            reference = opening.group("double_ref")
            if reference is None:
                reference = opening.group("single_ref")
            active = (
                cast(CitationKind, opening.group("kind")),
                reference.strip() if reference is not None else None,
                token_match.end(),
            )
            continue

        if closing is not None:
            if active is None or closing.group("kind") != active[0]:
                return None
            kind, reference, content_start = active
            excerpt = text[content_start : token_match.start()].strip()
            if not excerpt:
                # ``<quran ref="..."></quran>`` means the same as the
                # self-closing form: show the whole referenced record.
                citation = _find_by_ref(kind, reference, citations)
                if citation is None:
                    return None
                blocks.append(_card_from_citation(kind, citation["text"], citation, whole=True))
            else:
                citation = _match_citation(kind, excerpt, reference, citations)
                blocks.append(_card_from_citation(kind, excerpt, citation, whole=False))
            active = None
            cursor = token_match.end()
            continue

        # Any element other than the two exact semantic tags invalidates the
        # semantic parse. It will be neutralized in the native-Markdown fallback.
        return None

    if active is not None:
        return None

    # Catch dangling constructs such as ``<hadith`` that have no closing angle
    # bracket and therefore were not captured as tokens above.
    residual_parts: list[str] = []
    residual_cursor = 0
    for start, end in token_spans:
        residual_parts.append(text[residual_cursor:start])
        residual_cursor = end
    residual_parts.append(text[residual_cursor:])
    if _TAGLIKE_START.search("".join(residual_parts)):
        return None

    tail = _markdown_block(text[cursor:])
    if tail is not None:
        blocks.append(tail)
    return blocks


_ARABIC_DIGITS = str.maketrans(
    "0123456789", "\u0660\u0661\u0662\u0663\u0664\u0665\u0666\u0667\u0668\u0669"
)


def _ayah_marker(number: int) -> str:
    """The end-of-ayah sign with Arabic-Indic digits, e.g. ۝٢٥٥."""
    return "\u06dd" + str(number).translate(_ARABIC_DIGITS)


def _merge_verse_ranges(parts: Sequence[AnswerBlock | _Card]) -> list[AnswerBlock | _Card]:
    """Join back-to-back whole-verse cards into one card such as 2:255–257.

    Retrieval returns one ayah per record, so a passage would otherwise be split
    into a stack of near-identical cards. Only whole verses (never excerpts) of
    the same surah in strict ascending order are merged.
    """
    merged: list[AnswerBlock | _Card] = []
    for part in parts:
        previous = merged[-1] if merged else None
        if (
            isinstance(part, _Card)
            and isinstance(previous, _Card)
            and part.whole
            and previous.whole
            and part.block["kind"] == previous.block["kind"] == "quran"
            and part.surah is not None
            and part.surah == previous.surah
            and part.block["verses"]
            and previous.block["verses"]
            and part.block["verses"][0]["number"] == previous.block["verses"][-1]["number"] + 1
        ):
            verses = [*previous.block["verses"], *part.block["verses"]]
            first, last = verses[0]["number"], verses[-1]["number"]
            block = dict(previous.block)
            block.update(
                {
                    "text": "\n".join(verse["text"] for verse in verses),
                    "arabic": (
                        " ".join(f"{v['arabic']} {_ayah_marker(v['number'])}" for v in verses)
                        if all(v.get("arabic") for v in verses)
                        else None
                    ),
                    "locator": f"Quran {part.surah}:{first}\u2013{last}",
                    "url": quran_url(part.surah, first, last),
                    "verses": verses,
                    "context_after": part.block["context_after"],
                }
            )
            merged[-1] = _Card(
                cast(AnswerBlock, block), previous.ids + part.ids, part.surah, whole=True
            )
            continue
        merged.append(part)
    return merged


def _number_sources(
    parts: Sequence[AnswerBlock | _Card],
) -> tuple[list[AnswerBlock], list[SourceEntry]]:
    """Give each distinct cited record one number, in order of first use."""
    blocks: list[AnswerBlock] = []
    sources: list[SourceEntry] = []
    numbers: dict[tuple[str, ...], int] = {}
    for part in parts:
        if not isinstance(part, _Card):
            blocks.append(part)
            continue
        block = part.block
        if part.ids and block["title"] is not None and block["locator"] is not None:
            number = numbers.get(part.ids)
            if number is None:
                number = numbers[part.ids] = len(sources) + 1
                sources.append(
                    {
                        "number": number,
                        "kind": cast(CitationKind, block["kind"]),
                        "title": block["title"],
                        "locator": block["locator"],
                        "url": block["url"],
                    }
                )
            block["source"] = number
        blocks.append(block)
    return blocks, sources


def _literal_markdown(value: str) -> str:
    escaped_html = html.escape(value, quote=False)
    return _MARKDOWN_LITERAL.sub(r"\\\1", escaped_html)


def _quoted_markdown(block: AnswerBlock) -> str:
    verses = block["verses"] or []
    if len(verses) > 1:
        literal = "\n".join(
            f"\\({verse['number']}\\) {_literal_markdown(verse['text'])}" for verse in verses
        )
    else:
        literal = _literal_markdown(block["text"].strip())
    lines = literal.splitlines() or [literal]
    output = [f"> {line}" if line else ">" for line in lines]
    if block["arabic"]:
        output = [f"> {_literal_markdown(block['arabic'])}", ">", *output]

    if block["title"] is not None and block["locator"] is not None:
        footer = [block["title"], block["locator"]]
        if block["grading"]:
            footer.append(block["grading"])
        trusted_footer = " · ".join(_literal_markdown(item) for item in footer)
        output.extend([">", f"> — *{trusted_footer}*"])
    return "\n".join(output)


def _sources_markdown(sources: Sequence[SourceEntry]) -> str:
    lines = ["**Sources**", ""]
    for source in sources:
        label = _literal_markdown(f"{source['title']} · {source['locator']}")
        link = f" — [verify]({source['url']})" if source["url"] else ""
        lines.append(f"{source['number']}\\. {label}{link}")
    return "\n".join(lines)


def _fallback_from_blocks(
    blocks: Sequence[AnswerBlock],
    sources: Sequence[SourceEntry] = (),
) -> str:
    sections: list[str] = []
    for block in blocks:
        if block["kind"] == "markdown":
            section = block["text"].strip()
        else:
            section = _quoted_markdown(block)
        if section:
            sections.append(section)
    if sources:
        sections.append(_sources_markdown(sources))
    return "\n\n".join(sections)


def _copy_text(blocks: Sequence[AnswerBlock], sources: Sequence[SourceEntry]) -> str:
    """A plain-text version of the whole answer for pasting into chats or notes."""
    sections: list[str] = []
    for block in blocks:
        if block["kind"] == "markdown":
            sections.append(block["text"].strip())
            continue
        verses = block["verses"] or []
        if len(verses) > 1:
            quote = "\n".join(f"({verse['number']}) {verse['text']}" for verse in verses)
        else:
            quote = block["text"].strip()
        card = f"\u201c{quote}\u201d"
        if block["arabic"]:
            card = f"{block['arabic']}\n{card}"
        citation = ", ".join(item for item in (block["title"], block["locator"]) if item)
        if block["source"]:
            citation = f"[{block['source']}] {citation}"
        sections.append(f"{card}\n\u2014 {citation}" if citation else card)
    if sources:
        lines = ["Sources:"]
        for source in sources:
            link = f" {source['url']}" if source["url"] else ""
            lines.append(f"[{source['number']}] {source['title']}, {source['locator']}{link}")
        sections.append("\n".join(lines))
    return "\n\n".join(section for section in sections if section)


def _invalid_markup_fallback(text: str) -> str:
    # Remove only attempted semantic wrappers so users do not see internal
    # protocol tags. Other model HTML is escaped and displayed as inert text.
    without_semantic_wrappers = _SEMANTIC_TAG.sub("", text)
    return escape_model_markdown(without_semantic_wrappers).strip()


def render_semantic_answer(
    text: str,
    citations: Sequence[CitationRecord] = (),
) -> RenderedAnswer:
    """Parse IslamAI's tiny answer markup without executing model HTML.

    Only lowercase, non-nested ``quran`` and ``hadith`` elements are accepted.
    The preferred form is self-closing, ``<quran ref="Q-2-255"/>``: the card
    then shows the record's exact text, so the model never retypes it. A
    wrapped excerpt is still accepted for partial quotes; a trusted footer is
    added only when that excerpt is found in a same-kind record. Invalid markup
    always degrades to escaped Markdown.
    """

    current_citations = _current_citations(citations)
    parts = _parse_blocks(text, current_citations)
    if parts is None:
        fallback = _invalid_markup_fallback(text)
        return {
            "blocks": [_empty_block("markdown", fallback)] if fallback else [],
            "sources": [],
            "fallback_markdown": fallback,
            "copy_text": fallback,
            "has_cards": False,
        }

    blocks, sources = _number_sources(_merge_verse_ranges(parts))
    return {
        "blocks": blocks,
        "sources": sources,
        "fallback_markdown": _fallback_from_blocks(blocks, sources),
        "copy_text": _copy_text(blocks, sources),
        "has_cards": any(block["kind"] != "markdown" for block in blocks),
    }
