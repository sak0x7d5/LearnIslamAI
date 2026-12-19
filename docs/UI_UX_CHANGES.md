# UI/UX changes before public launch

This note explains what changed in the answer UI, why, and where to find it in
the code. It is meant to be read alongside the diff.

## 1. Reference-only citations (token saving, verbatim quotes)

**Before.** The model copied every verse or narration it quoted inside
`<quran ref="…">…</quran>`. That costs output tokens (the most expensive kind)
and risks small misquotes, which the renderer then had to detect.

**After.** The model writes only the reference, `<quran ref="Q-2-255"/>`, and
the renderer inserts the exact text from the retrieved record. A wrapped
excerpt is still accepted when a short part of a long narration is clearer.

- Prompt: `SYSTEM_PROMPT` in `src/core/graph.py`
- Parser: `_SELF_CLOSING_TAG` and `_find_by_ref` in `src/core/answer_rendering.py`
- An unknown reference renders nothing rather than an empty or invented card.

Rough saving: an average verse is about 35 tokens and an average narration about
107, against 10–14 tokens for a tag. An answer quoting two verses and two
narrations saves roughly 240 output tokens.

## 2. Leaner chat history

The next turn resends the conversation to the model. History now keeps the
model's compact tagged answer instead of the rendered Markdown with every quote
in full. Records retrieved earlier in the chat are kept in the session
(`known_citations` in `src/app.py`), so the model can cite them again without a
new search.

## 3. Verse ranges

Back-to-back whole verses of the same surah merge into one card such as
"Quran 2:255–257" with verse numbers inline (`_merge_verse_ranges`). Excerpts
and non-consecutive verses are never merged.

## 4. Richer source cards

All card data comes from the retrieved record, never from model text.

| Feature | Where |
| --- | --- |
| Numbered source badge, same number when a record is cited twice | `_number_sources` |
| Hadith grading badge; "Graded differently" when graders disagree | `grade_class`, `grade_label` in `citations.py` |
| Translation name (Sahih International) in the footer | `QURAN_TRANSLATION` |
| "Context": two verses before and after, read locally, no tokens | `SourceManager.get_quran_context` |
| "Verify" link to quran.com, or sunnah.com where numbering matches | `quran_url`, `hadith_url`, `SUNNAH_COM_SLUGS` |
| Copy menu: with citation, English only, Arabic only, Markdown quote | `SourceCard` in `AnswerView.jsx` |
| Sources list and "Copy answer" (plain text with sources) | `SourcesList`, `_copy_text` |

Sunnah.com links were spot-checked for each allow-listed collection. Sahih
Muslim and the Muwatta use different numbering there, so they get no link
rather than a wrong one.

## 5. Arabic Quran text

Quran cards show the Uthmani Arabic above the English when
`src/data/quran/arabic/quran-uthmani.txt` is present. It is the Tanzil Quran
Text, licensed CC BY 3.0 on condition that it is not changed and is credited,
so the file is stored byte-for-byte and credited in the Readme panel and
`THIRD_PARTY_NOTICES.md`. It is display data only: not embedded, not searched,
and never sent to the model. Arabic is shown only for whole verses, since an
English excerpt cannot be matched to part of the Arabic.

- Loader: `src/core/arabic_quran.py` (disables itself unless all 6,236 verses load)
- Download: `scripts/fetch_tanzil_arabic.py`
- Font: Amiri Quran, loaded in `public/stylesheet.css`, with system fallbacks

## 6. Welcome screen and Readme panel

Four starter questions, one per kind of question the app handles well (a
well-known passage, a Hadith theme, everyday guidance, history), and a rewritten
`chainlit.md` that explains how answers are built and what each card button does.

## Security notes

- Links are built server-side from integers and checked again in the
  component against `^https://(quran.com|sunnah.com)/…`; links open with
  `rel="noopener noreferrer"`.
- Persisted cards go through `sanitize_answer_view_props`, which keeps only the
  known fields and drops any link that is not on those two sites.
- Card text is still inserted as React text, never as HTML.
