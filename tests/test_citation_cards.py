"""Reference-only citations, verse ranges, numbered sources and card data."""

from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest
from langchain_core.documents import Document


PROJECT_ROOT = Path(__file__).resolve().parent.parent
SRC_DIR = PROJECT_ROOT / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from core.answer_rendering import render_semantic_answer  # noqa: E402
from core.arabic_quran import arabic_verse, parse_tanzil_text  # noqa: E402
from core.citations import (  # noqa: E402
    CitationRecord,
    citation_from_document,
    format_tool_content,
    grade_class,
    grade_label,
    hadith_url,
    quran_url,
)
from core.source_manager import SourceManager  # noqa: E402


def _verse(ayah: int, text: str, arabic: str | None = None) -> CitationRecord:
    record: CitationRecord = {
        "id": f"Q-2-{ayah}",
        "kind": "quran",
        "text": text,
        "title": "Al-Baqarah",
        "locator": f"Quran 2:{ayah}",
        "grading": None,
        "url": quran_url(2, ayah),
        "translation": "Sahih International",
        "surah": 2,
        "ayah": ayah,
        "context_before": [{"number": ayah - 1, "text": "before"}],
        "context_after": [{"number": ayah + 1, "text": "after"}],
    }
    if arabic:
        record["arabic"] = arabic
    return record


V255 = _verse(255, "Allah - there is no deity except Him.", "ٱللَّهُ لَآ إِلَٰهَ إِلَّا هُوَ")
V256 = _verse(256, "There shall be no compulsion in religion.", "لَآ إِكْرَاهَ فِى ٱلدِّينِ")
V257 = _verse(257, "Allah is the ally of those who believe.", "ٱللَّهُ وَلِىُّ ٱلَّذِينَ ءَامَنُوا۟")
HADITH: CitationRecord = {
    "id": "H-sunan-abu-dawud-12",
    "kind": "hadith",
    "text": "The Prophet said: Make things easy.",
    "title": "Sunan Abu Dawud",
    "locator": "Hadith 12",
    "grading": "Sahih — Al-Albani",
    "url": "https://sunnah.com/abudawud:12",
    "grade_class": "sahih",
}


def test_reference_only_tag_shows_the_records_exact_text():
    rendered = render_semantic_answer(
        'Mercy is central.\n\n<hadith ref="H-sunan-abu-dawud-12"/>',
        [HADITH],
    )

    card = rendered["blocks"][1]
    assert card["kind"] == "hadith"
    assert card["text"] == HADITH["text"]
    assert card["grade_class"] == "sahih"
    assert card["url"] == "https://sunnah.com/abudawud:12"
    assert card["source"] == 1
    assert rendered["has_cards"] is True


def test_empty_wrapped_tag_means_whole_record():
    rendered = render_semantic_answer('<quran ref="Q-2-255"></quran>', [V255])

    assert rendered["blocks"][0]["text"] == V255["text"]
    assert rendered["blocks"][0]["arabic"] == V255["arabic"]


def test_unknown_reference_renders_nothing_instead_of_inventing_text():
    rendered = render_semantic_answer('Intro.\n\n<quran ref="Q-99-1"/>\n\nOutro.', [V255])

    assert [block["kind"] for block in rendered["blocks"]] == ["markdown", "markdown"]
    assert rendered["sources"] == []
    assert rendered["has_cards"] is False


def test_reference_must_match_kind():
    rendered = render_semantic_answer('<hadith ref="Q-2-255"/>', [V255])

    assert rendered["blocks"] == []


def test_consecutive_whole_verses_merge_into_one_range_card():
    answer = '<quran ref="Q-2-255"/>\n<quran ref="Q-2-256"/>\n\n<quran ref="Q-2-257"/>'

    rendered = render_semantic_answer(answer, [V255, V256, V257])

    assert len(rendered["blocks"]) == 1
    card = rendered["blocks"][0]
    assert card["locator"] == "Quran 2:255\u2013257"
    assert card["url"] == "https://quran.com/2/255-257"
    assert [verse["number"] for verse in card["verses"]] == [255, 256, 257]
    assert card["context_before"] == V255["context_before"]
    assert card["context_after"] == V257["context_after"]
    assert "\u06dd\u0662\u0665\u0666" in card["arabic"]  # end-of-ayah sign with ٢٥٦
    assert len(rendered["sources"]) == 1


def test_non_consecutive_or_excerpt_verses_are_not_merged():
    gap = render_semantic_answer('<quran ref="Q-2-255"/>\n<quran ref="Q-2-257"/>', [V255, V257])
    excerpt = render_semantic_answer(
        '<quran ref="Q-2-255"/>\n<quran ref="Q-2-256">no compulsion in religion</quran>',
        [V255, V256],
    )

    assert len(gap["blocks"]) == 2
    assert len(excerpt["blocks"]) == 2
    assert excerpt["blocks"][1]["arabic"] is None  # Arabic only for whole verses


def test_sources_are_numbered_once_in_order_of_first_use():
    answer = (
        '<hadith ref="H-sunan-abu-dawud-12"/>\n\nThen:\n\n<quran ref="Q-2-255"/>\n\n'
        "Again:\n\n<hadith>Make things easy.</hadith>"
    )

    rendered = render_semantic_answer(answer, [V255, HADITH])

    numbers = [block["source"] for block in rendered["blocks"] if block["kind"] != "markdown"]
    assert numbers == [1, 2, 1]
    assert [(s["number"], s["locator"]) for s in rendered["sources"]] == [
        (1, "Hadith 12"),
        (2, "Quran 2:255"),
    ]


def test_fallback_and_copy_text_carry_sources_and_links():
    rendered = render_semantic_answer('Answer.\n\n<quran ref="Q-2-255"/>', [V255])

    assert "**Sources**" in rendered["fallback_markdown"]
    assert "[verify](https://quran.com/2/255)" in rendered["fallback_markdown"]
    assert V255["arabic"] in rendered["copy_text"]
    assert "\u201cAllah - there is no deity except Him.\u201d" in rendered["copy_text"]
    assert "[1] Al-Baqarah, Quran 2:255 https://quran.com/2/255" in rendered["copy_text"]


def test_untrusted_urls_in_records_are_dropped():
    record = {**HADITH, "url": "javascript:alert(1)"}

    rendered = render_semantic_answer('<hadith ref="H-sunan-abu-dawud-12"/>', [record])

    assert rendered["blocks"][0]["url"] is None


def test_tool_content_stays_lean():
    content = format_tool_content([V255])

    for display_only in ("quran.com", "before", "Sahih International", V255["arabic"]):
        assert display_only not in content


@pytest.mark.parametrize(
    ("grading", "expected"),
    [
        (None, None),
        ("Sahih — Al-Albani", "sahih"),
        ("Hasan Sahih — At-Tirmidhi", "hasan"),
        ("Sahih — Al-Albani; Da'if — Zubair Ali Zai", "daif"),
        ("Da\u2019if — Al-Albani", "daif"),
        ("Maudu — Al-Albani", "fabricated"),
        ("Unknown", "other"),
    ],
)
def test_grade_class_leans_to_the_weaker_grade(grading, expected):
    assert grade_class(grading) == expected


@pytest.mark.parametrize(
    ("grading", "expected"),
    [
        (None, None),
        ("Sahih — Al-Albani", "Sahih"),
        ("Hasan — Al-Albani", "Hasan"),
        ("Da'if — Al-Albani", "Da'if"),
        ("Sahih — Al-Albani; Daif — Zubair Ali Zai", "Graded differently"),
        ("Maudu — Al-Albani", "Fabricated"),
    ],
)
def test_grade_label_agrees_with_badge_colour(grading, expected):
    assert grade_label(grading) == expected


def test_hadith_links_only_for_collections_with_matching_numbers():
    assert hadith_url("hadith/english/eng-bukhari.json", 1.0) == "https://sunnah.com/bukhari:1"
    assert hadith_url("hadith/english/eng-nawawi.json", 3) == "https://sunnah.com/nawawi40:3"
    assert hadith_url("hadith/english/eng-muslim.json", 1) is None
    assert hadith_url("hadith/english/eng-bukhari.json", 402.2) is None
    assert hadith_url(None, 1) is None


def test_quran_citation_carries_context_and_link(tmp_path):
    source = tmp_path / "quran.json"
    source.write_text(
        json.dumps({f"1:{n}": {"t": f"verse {n}"} for n in range(1, 8)}), encoding="utf-8"
    )
    manager = SourceManager(tmp_path, allowed_roots=(tmp_path,))
    doc = Document(
        page_content="chunk",
        metadata={
            "type": "quran",
            "source_file": str(source),
            "json_key": "1:2",
            "surah_number": 1,
            "ayah_number": 2,
            "surah_name": "Al-Fatihah",
        },
    )

    record = citation_from_document(doc, kind="quran", source_manager=manager)

    assert record["url"] == "https://quran.com/1/2"
    assert record["translation"] == "Sahih International"
    assert record["context_before"] == [{"number": 1, "text": "verse 1"}]
    assert record["context_after"] == [
        {"number": 3, "text": "verse 3"},
        {"number": 4, "text": "verse 4"},
    ]


def test_tanzil_parser_skips_licence_comments(tmp_path):
    raw = "1|1|بِسْمِ ٱللَّهِ\n1|2|ٱلْحَمْدُ لِلَّهِ\n\n# Tanzil Quran Text\n# Copyright (C) Tanzil\n"

    assert parse_tanzil_text(raw) == {(1, 1): "بِسْمِ ٱللَّهِ", (1, 2): "ٱلْحَمْدُ لِلَّهِ"}

    partial = tmp_path / "partial.txt"
    partial.write_text(raw, encoding="utf-8")
    # An incomplete file disables Arabic rather than showing some verses only.
    assert arabic_verse(1, 1, partial) is None
