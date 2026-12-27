# Changelog

All notable changes to IslamAI will be documented in this file. The format is
based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and the
project intends to use [Semantic Versioning](https://semver.org/) after its
first public release.

## [Unreleased]

### Added

- Reference-only citations: the model writes `<quran ref="Q-2-255"/>` and the
  app inserts the exact verse or narration, so quotes are always verbatim and the
  model no longer spends output tokens retyping them. Wrapped excerpts still work.
- Consecutive whole verses merge into one card (for example Quran 2:255–257).
- Chat history keeps the compact tagged answer instead of every quote in full;
  citations from earlier turns stay citable through a per-chat record cache.
- Source cards: numbered source badges, Hadith grading badges (with "Graded
  differently" when graders disagree), translation name, "Context" for the
  surrounding verses, "Verify" links to quran.com and to sunnah.com for
  collections whose numbering was checked, and a copy menu (with citation,
  English only, Arabic only, Markdown quote).
- Optional Uthmani Arabic above Quran translations from the Tanzil Quran Text
  (CC BY 3.0, kept verbatim), fetched with `scripts/fetch_tanzil_arabic.py`.
- A numbered Sources list under each answer with "Copy answer" (plain text with
  sources), and a Sources section in the Markdown fallback.
- Four starter questions and a rewritten Readme panel that explains how answers
  are built.

- Reproducible Windows bootstrap using pinned `uv`, Python 3.12, CPU PyTorch,
  SentenceTransformers, and CPU FAISS.
- Validated English corpus manifest, first-run indexing progress, staged updates,
  atomic activation, and rollback support.
- Structured, path-free Quran/Hadith tool records with deterministic references.
- Safe green Quran and blue Hadith quotation cards with trusted collection,
  locator, and grading footers when the excerpt matches a current search result.
- A compact per-answer search activity that groups repeated and mixed retrieval calls.
- Normal partial quotations no longer depend on brittle machine-only citation markers;
  missing or invalid display references never reject an answer.
- Open-source project documentation, contribution policy, security policy,
  conduct policy, third-party notices, and a Windows CI definition.
- Dark theme by default with a green-accented palette in `public/theme.json`,
  a project logo, favicon, and assistant avatar in place of the Chainlit defaults,
  a project-specific footer disclaimer, and page metadata that points at this
  repository. The Windows launcher now ships the customized UI strings with the
  per-launch runtime root.

### Changed

- The ten English Hadith editions are now pinned to upstream commit
  `df57907be352` of `fawazahmed0/hadith-api` instead of the mutable ref `1`,
  after verifying each bundled file byte-for-byte against that commit.
- Mutable models, indexes, history, and update state now live under
  `%LOCALAPPDATA%\IslamAI` by default.
- Gemini defaults to the stable `gemini-3.1-flash-lite` model and graph creation
  is deferred until a validated API key is available.
- Repeated search tool calls render as ordered entries inside one collapsed,
  correctly parented activity step above the final answer.
- The Windows launcher now accepts an already-correct default-port origin
  allowlist while still generating exact origins for custom ports.
- Source-card CSS is carried by the trusted `AnswerView` component and mirrored
  in a versioned global stylesheet, so either cached asset can be stale safely.

### Fixed

- Corpus validation now hashes assets over CRLF-normalized bytes, so a
  pre-existing checkout or an editor that converts line endings can no longer
  fail first-run validation; a genuine content change still fails, and the
  chat and terminal now name the offending file with a recovery hint instead
  of a bare `CorpusManifestError`.
- When the default port is busy and `-Port` was not given (the double-click
  launcher cannot pass one), the Windows launcher now scans upward for a free
  loopback port and reports it, instead of failing. An explicit `-Port` that is
  busy still fails loudly, and a running IslamAI on any probed port is reused.
- Corpus manifest hashes are now computed from the canonical LF bytes Git stores,
  and `.gitattributes` exempts `src/data/` from end-of-line conversion. Previously
  eleven hashes matched only a Windows checkout with `core.autocrlf=true`, and the
  Surah-name lookup matched only an LF checkout, so first-run corpus validation
  failed on every platform. Corpus version `2026.09.13.1` (release sequence 2)
  carries the corrected manifest; the corpus bytes are unchanged.

### Security

- Disabled raw HTML, arbitrary uploads, wildcard origins, and full
  chain-of-thought display.
- Source-card styling and classes are owned by an allowlisted React component;
  Gemini cannot supply executable HTML, CSS classes, URLs, or trusted footer text.
- Kept the server loopback-bound and API secrets out of session and database
  metadata.

### Known publication blocker

- Redistribution rights for the underlying bundled English Quran and Hadith
  translations remain unresolved. The project must not be publicly released
  until the corpus rights gate in `THIRD_PARTY_NOTICES.md` is closed.
