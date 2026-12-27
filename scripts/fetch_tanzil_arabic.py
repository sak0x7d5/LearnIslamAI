"""Download the Tanzil Uthmani Quran text used for the Arabic on source cards.

Run once from the repository root:

    python scripts/fetch_tanzil_arabic.py

The file is saved unmodified, as the Tanzil licence requires
(https://tanzil.net/docs/text_license). It is checked for all 6,236 verses
before it replaces anything.
"""

from __future__ import annotations

import sys
import urllib.request
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from core.arabic_quran import (  # noqa: E402
    ARABIC_QURAN_PATH,
    EXPECTED_VERSE_COUNT,
    parse_tanzil_text,
)


# txt-2 is "sura|aya|text" with Tanzil's licence notice appended as comments.
TANZIL_URL = (
    "https://tanzil.net/pub/download/index.php"
    "?marks=true&sajdah=true&rub=false&tatweel=true"
    "&quranType=uthmani&outType=txt-2&agree=true"
)


def main() -> int:
    print(f"Downloading Tanzil Uthmani text from {TANZIL_URL}")
    request = urllib.request.Request(TANZIL_URL, headers={"User-Agent": "IslamAI-setup"})
    with urllib.request.urlopen(request, timeout=120) as response:
        raw = response.read()
    text = raw.decode("utf-8-sig")
    verses = parse_tanzil_text(text)
    if len(verses) != EXPECTED_VERSE_COUNT:
        print(f"Expected {EXPECTED_VERSE_COUNT} verses but got {len(verses)}; nothing saved.")
        return 1
    if "tanzil" not in text.lower():
        print("The download is missing Tanzil's licence notice; nothing saved.")
        return 1
    ARABIC_QURAN_PATH.parent.mkdir(parents=True, exist_ok=True)
    ARABIC_QURAN_PATH.write_bytes(raw)
    print(f"Saved {len(verses)} verses to {ARABIC_QURAN_PATH.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
