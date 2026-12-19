from __future__ import annotations

import hashlib
import re
from pathlib import Path
from typing import Any, Literal, NotRequired, TypedDict

from langchain_core.documents import Document

from core.arabic_quran import arabic_verse
from core.source_manager import SourceManager


CitationKind = Literal["quran", "hadith"]
GradeClass = Literal["sahih", "hasan", "daif", "fabricated", "other"]

QURAN_TRANSLATION = "Sahih International"

# Collections whose bundled ``hadithnumber`` is the same number sunnah.com uses
# in its ``/<slug>:<number>`` links. Collections left out (for example Sahih
# Muslim and the Muwatta, which sunnah.com numbers differently) get no
# "Verify" link rather than a link to the wrong narration. Spot-checked by
# opening one mid-collection number per slug on sunnah.com (2026-12-19).
SUNNAH_COM_SLUGS = {
    "eng-bukhari": "bukhari",
    "eng-abudawud": "abudawud",
    "eng-tirmidhi": "tirmidhi",
    "eng-nasai": "nasai",
    "eng-ibnmajah": "ibnmajah",
    "eng-nawawi": "nawawi40",
    "eng-qudsi": "qudsi40",
    "eng-dehlawi": "shahwaliullah40",
}


class VerseText(TypedDict):
    number: int
    text: str
    arabic: NotRequired[str | None]


class CitationRecord(TypedDict):
    id: str
    kind: CitationKind
    text: str
    title: str
    locator: str
    grading: str | None
    # Optional display data. None of it is sent to the model; it only enriches
    # the source cards, so older records without these keys still render.
    url: NotRequired[str | None]
    grade_class: NotRequired[GradeClass | None]
    grade_label: NotRequired[str | None]
    translation: NotRequired[str | None]
    arabic: NotRequired[str | None]
    surah: NotRequired[int | None]
    ayah: NotRequired[int | None]
    context_before: NotRequired[list[VerseText]]
    context_after: NotRequired[list[VerseText]]


def _slug(value: Any) -> str:
    cleaned = re.sub(r"[^a-z0-9]+", "-", str(value).lower()).strip("-")
    return cleaned or "source"


def _number(value: Any) -> str:
    if isinstance(value, float) and value.is_integer():
        return str(int(value))
    return str(value).strip()


def _grading(value: Any) -> str | None:
    if not value:
        return None
    if isinstance(value, str):
        return value
    if isinstance(value, dict):
        grade = value.get("grade")
        author = value.get("name") or value.get("author")
        if grade and author:
            return f"{grade} — {author}"
        return str(grade or author) if grade or author else None
    if isinstance(value, list):
        values = [item for item in (_grading(item) for item in value) if item]
        return "; ".join(values) or None
    return str(value)


def grade_class(grading: str | None) -> GradeClass | None:
    """Map a free-text grading to a badge colour, leaning to the weaker grade.

    Graders often disagree, so if any grader calls a narration weak the badge
    says so; the full grading text is still shown beside it.
    """
    if not grading:
        return None
    value = grading.casefold().replace("’", "'")
    if any(word in value for word in ("maudu", "mawdu", "fabricated", "munkar")):
        return "fabricated"
    if any(word in value for word in ("da'if", "daif", "da`if", "weak", "shadh")):
        return "daif"
    if "hasan" in value and not value.lstrip().startswith("sahih"):
        return "hasan"
    if "sahih" in value:
        return "sahih"
    return "other"


_GRADE_LABELS = {
    "sahih": "Sahih",
    "hasan": "Hasan",
    "daif": "Da'if",
    "fabricated": "Fabricated",
}


def grade_label(grading: str | None) -> str | None:
    """Short badge text that agrees with ``grade_class``.

    When graders disagree (one says sahih, another da'if) the badge says
    "Graded differently" instead of picking a side; the footer lists them all.
    """
    badge = grade_class(grading)
    if badge is None or grading is None:
        return None
    if badge == "other":
        return grading.split(";")[0].split("\u2014")[0].strip() or None
    value = grading.casefold()
    if badge in ("daif", "fabricated") and ("sahih" in value or "hasan" in value):
        return "Graded differently"
    return _GRADE_LABELS[badge]


def _whole_number(value: Any) -> int | None:
    try:
        number = float(value)
    except (TypeError, ValueError):
        return None
    return int(number) if number.is_integer() and number > 0 else None


def quran_url(surah: int, first_ayah: int, last_ayah: int | None = None) -> str:
    """Build a quran.com link only from integers, never from model text."""
    span = f"{first_ayah}-{last_ayah}" if last_ayah and last_ayah != first_ayah else str(first_ayah)
    return f"https://quran.com/{int(surah)}/{span}"


def hadith_url(source_id: Any, hadith_number: Any) -> str | None:
    if not isinstance(source_id, str):
        return None
    slug = SUNNAH_COM_SLUGS.get(Path(source_id).stem)
    number = _whole_number(hadith_number)
    if slug is None or number is None:
        return None
    return f"https://sunnah.com/{slug}:{number}"


def citation_from_document(
    document: Document,
    *,
    kind: CitationKind,
    source_manager: SourceManager,
) -> CitationRecord:
    metadata = dict(document.metadata)
    text = source_manager.get_full_text(metadata) or document.page_content
    extras: dict[str, Any] = {}
    if kind == "quran":
        surah = _number(metadata.get("surah_number", "?"))
        ayah = _number(metadata.get("ayah_number", "?"))
        title = metadata.get("surah_name") or f"Surah {surah}"
        locator = f"Quran {surah}:{ayah}"
        citation_id = f"Q-{surah}-{ayah}"
        grading = None
        surah_number, ayah_number = _whole_number(surah), _whole_number(ayah)
        extras["translation"] = QURAN_TRANSLATION
        extras["surah"] = surah_number
        extras["ayah"] = ayah_number
        if surah_number and ayah_number:
            extras["url"] = quran_url(surah_number, ayah_number)
            extras["arabic"] = arabic_verse(surah_number, ayah_number)
            before, after = source_manager.get_quran_context(metadata, surah_number, ayah_number)
            extras["context_before"] = before
            extras["context_after"] = after
    else:
        title = str(metadata.get("name") or Path(str(metadata.get("source_file", "Hadith"))).stem)
        hadith_number = _number(metadata.get("hadithnumber", "?"))
        locator = f"Hadith {hadith_number}"
        citation_id = f"H-{_slug(title)}-{_slug(hadith_number)}"
        grading = _grading(metadata.get("grades") or metadata.get("grading"))
        extras["url"] = hadith_url(metadata.get("source_id"), metadata.get("hadithnumber"))
        extras["grade_class"] = grade_class(grading)
        extras["grade_label"] = grade_label(grading)

    if "?" in citation_id:
        digest = hashlib.sha256(f"{kind}|{title}|{locator}|{text}".encode("utf-8")).hexdigest()[:12]
        citation_id = f"{kind[0].upper()}-{digest}"

    record: CitationRecord = {
        "id": citation_id,
        "kind": kind,
        "text": text.strip(),
        "title": str(title),
        "locator": locator,
        "grading": grading,
    }
    record.update(extras)  # type: ignore[typeddict-item]
    return record


def deduplicate_citations(records: list[CitationRecord]) -> list[CitationRecord]:
    output: list[CitationRecord] = []
    seen: set[str] = set()
    for record in records:
        if record["id"] not in seen:
            seen.add(record["id"])
            output.append(record)
    return output


def format_tool_content(records: list[CitationRecord]) -> str:
    """Give the model only what it needs to choose and cite a record.

    Links, context verses and badge data stay out of this string: they are
    display-only, and every extra character here is paid for in input tokens.
    """
    if not records:
        return "No relevant source records were found."
    blocks = []
    for record in records:
        grading = f"\nGrading: {record['grading']}" if record["grading"] else ""
        blocks.append(
            f"Reference: {record['id']}\n"
            f"Source: {record['title']} — {record['locator']}{grading}\n"
            f"Text: {record['text']}"
        )
    return "\n\n---\n\n".join(blocks)
