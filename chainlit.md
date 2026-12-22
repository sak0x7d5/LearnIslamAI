# IslamAI

Ask a question about the Quran or Hadith and get an answer built only from the
sources it finds, with every verse and narration shown in full and linked.

## How it works

1. **Search.** Your question is turned into one or more precise searches over
   the bundled English Quran and ten Hadith collections (local FAISS index, BGE
   embeddings).
2. **Answer.** An AI model reads only the passages that were found and writes a
   short answer. It cites a passage by its reference, for example `Quran 2:255`.
3. **Render.** IslamAI fills in each cited passage itself, from the source files,
   so quotes are always word-for-word and never retyped by the model.

## On every source card

- **Arabic and English.** Quran cards show the Uthmani Arabic above the Sahih
  International translation. Consecutive verses are joined into one card.
- **Grading.** Hadith cards show a coloured badge for the grading. If graders
  disagree, the badge says so, and every grader is listed underneath.
- **Context.** Open the verses just before and after a Quran passage.
- **Verify.** Open the passage on quran.com or sunnah.com, where the numbering
  matches.
- **Copy.** Copy the text with its citation, the English or Arabic alone, or a
  Markdown quote. **Copy answer** under the sources copies everything.

## Please keep in mind

- IslamAI is **not a fatwa authority** and not a substitute for qualified
  scholarship. AI output can be incomplete or wrong.
- Verify citations in a trusted printed or online edition.
- Your question and the passages found are sent to the configured AI model
  provider to write the answer.

Specific wording, names and themes give the best matches.

Arabic Quran text: Tanzil Quran Text (Uthmani), © Tanzil Project, used
unchanged under the Creative Commons Attribution 3.0 licence.
Source: [tanzil.net](https://tanzil.net).
