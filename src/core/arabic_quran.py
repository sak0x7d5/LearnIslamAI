"""Optional Arabic (Uthmani) Quran text shown above the English translation.

The text is the Tanzil Project's Uthmani edition, kept byte-for-byte as
Tanzil distributes it (its licence forbids changes and requires the notice at
the end of the file to stay). It is display data only: it is not embedded or
searched, and it is never sent to the model, so it costs no tokens.

If the file is missing, cards simply show English only. Fetch it with
``python scripts/fetch_tanzil_arabic.py``.
"""

from __future__ import annotations

from functools import lru_cache
from pathlib import Path

from core.config import BUNDLED_DATA_DIR, logger


ARABIC_QURAN_PATH = BUNDLED_DATA_DIR / "quran" / "arabic" / "quran-uthmani.txt"
ARABIC_ATTRIBUTION = "Tanzil Quran Text (Uthmani), tanzil.net"
EXPECTED_VERSE_COUNT = 6236


def parse_tanzil_text(raw: str) -> dict[tuple[int, int], str]:
    """Parse Tanzil's ``sura|aya|text`` export, skipping its comment lines."""
    verses: dict[tuple[int, int], str] = {}
    for line in raw.splitlines():
        if not line.strip() or line.startswith("#"):
            continue
        parts = line.split("|", 2)
        if len(parts) != 3:
            continue
        surah, ayah, text = parts
        if surah.isdigit() and ayah.isdigit() and text.strip():
            verses[(int(surah), int(ayah))] = text.strip()
    return verses


@lru_cache(maxsize=2)
def _load(path: str) -> dict[tuple[int, int], str]:
    file_path = Path(path)
    if not file_path.is_file():
        return {}
    try:
        verses = parse_tanzil_text(file_path.read_text(encoding="utf-8-sig"))
    except (OSError, UnicodeDecodeError) as exc:
        logger.warning("Arabic Quran text could not be read: %s", exc)
        return {}
    if len(verses) != EXPECTED_VERSE_COUNT:
        logger.warning(
            "Arabic Quran text has %d verses, expected %d; Arabic is disabled.",
            len(verses),
            EXPECTED_VERSE_COUNT,
        )
        return {}
    return verses


def arabic_verse(surah: int, ayah: int, path: Path = ARABIC_QURAN_PATH) -> str | None:
    return _load(str(path)).get((surah, ayah))
