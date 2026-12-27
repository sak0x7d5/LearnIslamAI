import React, { useEffect, useId, useMemo, useRef, useState } from "react";
import {
  BookOpenText,
  Check,
  ChevronDown,
  Copy,
  ExternalLink,
  ListOrdered,
  ScrollText,
  TextQuote,
  TriangleAlert,
} from "lucide-react";
import { Markdown } from "@/components/markdown";

const CARD_VARIANTS = Object.freeze({
  quran: Object.freeze({
    className: "islamai-source-card islamai-source-card--quran",
    label: "Quran",
    Icon: BookOpenText,
  }),
  hadith: Object.freeze({
    className: "islamai-source-card islamai-source-card--hadith",
    label: "Hadith",
    Icon: ScrollText,
  }),
});

const DEFAULT_POINTER = Object.freeze({ x: 50, y: 18 });

const ANSWER_VIEW_STYLES = String.raw`
  /* Hide the native fallback only after this component and its styles mount. */
  .message-content:has(.inline-custom .islamai-answer-view)
    > .flex.flex-col.gap-4:first-child {
    display: none;
  }

  .islamai-answer-view {
    --islamai-quran-accent: #167a55;
    --islamai-quran-border: rgba(22, 122, 85, 0.3);
    --islamai-quran-surface: linear-gradient(135deg, #f6fcf8 0%, #edf8f2 100%);
    --islamai-quran-glow: rgba(22, 122, 85, 0.13);
    --islamai-hadith-accent: #3c639d;
    --islamai-hadith-border: rgba(60, 99, 157, 0.3);
    --islamai-hadith-surface: linear-gradient(135deg, #f7faff 0%, #edf3fc 100%);
    --islamai-hadith-glow: rgba(60, 99, 157, 0.13);
    --islamai-card-text: #19231f;
    --islamai-card-muted: #55615c;
    --islamai-card-divider: rgba(25, 35, 31, 0.1);
    display: flex;
    width: 100%;
    min-width: 0;
    flex-direction: column;
    gap: 0.95rem;
  }

  .dark .islamai-answer-view,
  [data-theme="dark"] .islamai-answer-view {
    --islamai-quran-accent: #73d3a3;
    --islamai-quran-border: rgba(115, 211, 163, 0.25);
    --islamai-quran-surface: linear-gradient(
      135deg,
      rgba(20, 67, 49, 0.42),
      rgba(13, 41, 31, 0.58)
    );
    --islamai-quran-glow: rgba(115, 211, 163, 0.12);
    --islamai-hadith-accent: #9ab8ed;
    --islamai-hadith-border: rgba(154, 184, 237, 0.25);
    --islamai-hadith-surface: linear-gradient(
      135deg,
      rgba(31, 51, 83, 0.46),
      rgba(20, 34, 57, 0.62)
    );
    --islamai-hadith-glow: rgba(154, 184, 237, 0.12);
    --islamai-card-text: #edf5f1;
    --islamai-card-muted: #abbab2;
    --islamai-card-divider: rgba(237, 245, 241, 0.11);
  }

  .islamai-answer-prose {
    min-width: 0;
  }

  .islamai-answer-prose:first-child > :first-child,
  .islamai-answer-prose:first-child > :first-child > :first-child {
    margin-top: 0;
  }

  .islamai-answer-prose:last-child > :last-child,
  .islamai-answer-prose:last-child > :last-child > :last-child {
    margin-bottom: 0;
  }

  .islamai-source-card {
    --islamai-accent: var(--islamai-quran-accent);
    --islamai-border: var(--islamai-quran-border);
    --islamai-surface: var(--islamai-quran-surface);
    --islamai-glow: var(--islamai-quran-glow);
    --islamai-glow-x: 50%;
    --islamai-glow-y: 18%;
    position: relative;
    isolation: isolate;
    width: 100%;
    min-width: 0;
    margin: 0.1rem 0;
    padding: 1rem 1.1rem 0.9rem 1.2rem;
    /* Not overflow: hidden, so the copy menu can extend past the card. */
    overflow: visible;
    color: var(--islamai-card-text);
    background: var(--islamai-surface);
    border: 1px solid var(--islamai-border);
    border-inline-start: 3px solid var(--islamai-accent);
    border-radius: 0.9rem;
    box-shadow:
      0 1px 2px rgba(15, 23, 42, 0.04),
      0 8px 24px rgba(15, 23, 42, 0.035);
  }

  .islamai-source-card--quran {
    --islamai-accent: var(--islamai-quran-accent);
    --islamai-border: var(--islamai-quran-border);
    --islamai-surface: var(--islamai-quran-surface);
    --islamai-glow: var(--islamai-quran-glow);
  }

  .islamai-source-card--hadith {
    --islamai-accent: var(--islamai-hadith-accent);
    --islamai-border: var(--islamai-hadith-border);
    --islamai-surface: var(--islamai-hadith-surface);
    --islamai-glow: var(--islamai-hadith-glow);
  }

  .islamai-source-card::before {
    position: absolute;
    z-index: -1;
    inset: 0;
    content: "";
    pointer-events: none;
    border-radius: inherit;
    opacity: 0;
    background: radial-gradient(
      20rem circle at var(--islamai-glow-x) var(--islamai-glow-y),
      var(--islamai-glow),
      transparent 72%
    );
    transition: opacity 180ms ease;
  }

  .islamai-source-card__header {
    position: relative;
    z-index: 1;
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 1rem;
    margin-bottom: 0.7rem;
  }

  .islamai-source-card__kind {
    display: inline-flex;
    align-items: center;
    gap: 0.42rem;
    color: var(--islamai-accent);
    font-size: 0.72rem;
    font-weight: 700;
    line-height: 1;
    letter-spacing: 0.095em;
    text-transform: uppercase;
  }

  .islamai-source-card__kind svg,
  .islamai-source-card__copy svg {
    width: 0.95rem;
    height: 0.95rem;
    flex: 0 0 auto;
  }

  .islamai-source-card__copy {
    display: inline-flex;
    min-height: 2rem;
    align-items: center;
    justify-content: center;
    gap: 0.38rem;
    padding: 0.35rem 0.55rem;
    color: var(--islamai-card-muted);
    font: inherit;
    font-size: 0.72rem;
    font-weight: 600;
    line-height: 1;
    background: transparent;
    border: 1px solid transparent;
    border-radius: 0.55rem;
    cursor: pointer;
    opacity: 0.75;
    transition:
      color 160ms ease,
      background-color 160ms ease,
      border-color 160ms ease,
      opacity 160ms ease,
      transform 160ms ease;
  }

  .islamai-source-card__copy:hover {
    color: var(--islamai-accent);
    background: var(--islamai-glow);
    border-color: var(--islamai-border);
    opacity: 1;
  }

  .islamai-source-card__copy:focus-visible {
    color: var(--islamai-accent);
    outline: 2px solid var(--islamai-accent);
    outline-offset: 2px;
    opacity: 1;
  }

  .islamai-source-card__copy:active {
    transform: scale(0.97);
  }

  .islamai-source-card__quote {
    position: relative;
    z-index: 1;
    margin: 0;
    padding: 0;
    color: var(--islamai-card-text);
    font-family: "Iowan Old Style", "Palatino Linotype", Palatino, Georgia, serif;
    font-size: clamp(1rem, 0.96rem + 0.18vw, 1.08rem);
    font-weight: 400;
    line-height: 1.72;
    text-wrap: pretty;
    white-space: pre-wrap;
  }

  .islamai-source-card__footer {
    position: relative;
    z-index: 1;
    display: flex;
    align-items: center;
    flex-wrap: wrap;
    gap: 0.25rem 0.48rem;
    margin-top: 0.85rem;
    padding-top: 0.72rem;
    color: var(--islamai-card-muted);
    border-top: 1px solid var(--islamai-card-divider);
    font-size: 0.74rem;
    font-weight: 550;
    line-height: 1.45;
  }

  .islamai-source-card__footer > [aria-hidden="true"] {
    color: var(--islamai-accent);
    opacity: 0.55;
  }


  .islamai-source-card__badges {
    display: inline-flex;
    min-width: 0;
    align-items: center;
    flex-wrap: wrap;
    gap: 0.4rem;
  }

  .islamai-source-number {
    display: inline-flex;
    min-width: 1.45rem;
    height: 1.45rem;
    align-items: center;
    justify-content: center;
    padding: 0 0.35rem;
    color: var(--islamai-accent);
    font-size: 0.7rem;
    font-weight: 700;
    font-variant-numeric: tabular-nums;
    background: var(--islamai-glow);
    border: 1px solid var(--islamai-border);
    border-radius: 999px;
  }

  .islamai-grade {
    display: inline-flex;
    align-items: center;
    padding: 0.18rem 0.5rem;
    font-size: 0.68rem;
    font-weight: 700;
    line-height: 1.2;
    letter-spacing: 0.02em;
    border: 1px solid currentColor;
    border-radius: 999px;
  }

  .islamai-grade--sahih { color: #1f8a5b; }
  .islamai-grade--hasan { color: #2f7e8c; }
  .islamai-grade--daif { color: #b7791f; }
  .islamai-grade--fabricated { color: #c0392b; }
  .islamai-grade--other { color: var(--islamai-card-muted); }

  .dark .islamai-grade--sahih, [data-theme="dark"] .islamai-grade--sahih { color: #7ddcaa; }
  .dark .islamai-grade--hasan, [data-theme="dark"] .islamai-grade--hasan { color: #7fd0dc; }
  .dark .islamai-grade--daif, [data-theme="dark"] .islamai-grade--daif { color: #f3c26b; }
  .dark .islamai-grade--fabricated,
  [data-theme="dark"] .islamai-grade--fabricated { color: #f28b82; }

  .islamai-source-card__actions {
    position: relative;
    display: inline-flex;
    flex: 0 0 auto;
    align-items: center;
    gap: 0.15rem;
  }

  .islamai-source-card__menu {
    position: absolute;
    z-index: 5;
    top: calc(100% + 0.3rem);
    right: 0;
    display: flex;
    min-width: 12rem;
    flex-direction: column;
    padding: 0.3rem;
    background: hsl(var(--popover, 0 0% 100%));
    color: hsl(var(--popover-foreground, 222 47% 11%));
    border: 1px solid var(--islamai-border);
    border-radius: 0.7rem;
    box-shadow: 0 12px 32px rgba(15, 23, 42, 0.18);
  }

  .islamai-source-card__menu button {
    display: flex;
    align-items: center;
    gap: 0.5rem;
    padding: 0.5rem 0.6rem;
    color: inherit;
    font: inherit;
    font-size: 0.78rem;
    text-align: start;
    background: transparent;
    border: 0;
    border-radius: 0.45rem;
    cursor: pointer;
  }

  .islamai-source-card--menu-open {
    z-index: 10;
  }

  .islamai-source-card__menu svg {
    width: 0.9rem;
    height: 0.9rem;
    flex: 0 0 auto;
  }

  .islamai-source-card__menu button:hover,
  .islamai-source-card__menu button:focus-visible {
    background: var(--islamai-glow);
    outline: none;
  }

  a.islamai-source-card__copy {
    text-decoration: none;
  }

  .islamai-source-card__arabic {
    position: relative;
    z-index: 1;
    margin: 0 0 0.75rem;
    color: var(--islamai-card-text);
    font-family: "Amiri Quran", "Amiri", "Scheherazade New", "Noto Naskh Arabic",
      "Traditional Arabic", serif;
    font-size: clamp(1.35rem, 1.2rem + 0.6vw, 1.65rem);
    line-height: 2.15;
    text-align: right;
    word-spacing: 0.05em;
  }

  .islamai-ayah-marker {
    display: inline-flex;
    min-width: 1.75em;
    height: 1.75em;
    align-items: center;
    justify-content: center;
    margin-inline: 0.15em;
    padding: 0 0.2em;
    color: var(--islamai-accent);
    font-size: 0.62em;
    line-height: 1;
    vertical-align: middle;
    border: 1.5px solid var(--islamai-border);
    border-radius: 999px;
  }

  .islamai-verse-number {
    margin-inline-end: 0.3em;
    color: var(--islamai-accent);
    font-family: var(--font-sans, sans-serif);
    font-size: 0.68em;
    font-weight: 700;
    vertical-align: super;
  }

  .islamai-source-card__context {
    position: relative;
    z-index: 1;
    margin: 0.2rem 0 0.75rem;
    padding-inline-start: 0.75rem;
    color: var(--islamai-card-muted);
    font-family: "Iowan Old Style", "Palatino Linotype", Palatino, Georgia, serif;
    font-size: 0.92rem;
    line-height: 1.6;
    border-inline-start: 2px dashed var(--islamai-border);
  }

  .islamai-source-card__context p {
    margin: 0.25rem 0;
  }

  .islamai-source-card__context--after {
    margin: 0.75rem 0 0.2rem;
  }

  .islamai-answer-sources {
    --islamai-accent: var(--islamai-quran-accent);
    --islamai-border: var(--islamai-quran-border);
    --islamai-glow: var(--islamai-quran-glow);
    display: flex;
    flex-direction: column;
    gap: 0.55rem;
    margin-top: 0.25rem;
    padding-top: 0.85rem;
    border-top: 1px solid var(--islamai-card-divider);
  }

  .islamai-answer-sources__header {
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 0.75rem;
  }

  .islamai-answer-sources__title {
    display: inline-flex;
    align-items: center;
    gap: 0.4rem;
    margin: 0;
    color: var(--islamai-card-muted);
    font-size: 0.72rem;
    font-weight: 700;
    letter-spacing: 0.09em;
    text-transform: uppercase;
  }

  .islamai-answer-sources__title svg {
    width: 0.9rem;
    height: 0.9rem;
  }

  .islamai-answer-sources ol {
    display: flex;
    flex-direction: column;
    gap: 0.3rem;
    margin: 0;
    padding: 0;
    list-style: none;
    font-size: 0.82rem;
  }

  .islamai-answer-sources li {
    display: flex;
    align-items: baseline;
    flex-wrap: wrap;
    gap: 0.25rem 0.5rem;
  }

  .islamai-answer-sources li a {
    display: inline-flex;
    align-items: center;
    gap: 0.2rem;
    color: var(--islamai-quran-accent);
    font-size: 0.76rem;
    font-weight: 600;
    text-decoration: none;
  }

  .islamai-answer-sources li a:hover {
    text-decoration: underline;
  }

  .islamai-answer-sources li a svg {
    width: 0.75rem;
    height: 0.75rem;
  }

  .islamai-answer-sources .islamai-source-card__copy {
    --islamai-accent: var(--islamai-quran-accent);
    --islamai-border: var(--islamai-quran-border);
    --islamai-glow: var(--islamai-quran-glow);
  }

  @media (hover: hover) and (pointer: fine) {
    .islamai-source-card:hover::before,
    .islamai-source-card:focus-within::before {
      opacity: 1;
    }
  }

  @media (max-width: 40rem) {
    .islamai-answer-view {
      gap: 0.8rem;
    }

    .islamai-source-card {
      padding: 0.9rem 0.9rem 0.82rem 1rem;
      border-radius: 0.78rem;
    }

    .islamai-source-card__header {
      gap: 0.4rem;
      margin-bottom: 0.58rem;
    }

    .islamai-source-card__badges {
      gap: 0.3rem;
    }

    .islamai-source-card__actions {
      gap: 0;
    }

    .islamai-source-card__copy {
      min-width: 2.4rem;
      min-height: 2.4rem;
      padding: 0.35rem;
      opacity: 1;
    }

    .islamai-source-card__arabic {
      line-height: 2;
    }

    .islamai-source-card__copy span {
      position: absolute;
      width: 1px;
      height: 1px;
      padding: 0;
      overflow: hidden;
      clip: rect(0, 0, 0, 0);
      white-space: nowrap;
      border: 0;
    }
  }

  @media (prefers-reduced-motion: reduce) {
    .islamai-source-card::before,
    .islamai-source-card__copy {
      transition: none;
    }

    .islamai-source-card__copy:active {
      transform: none;
    }
  }

  @media print {
    .islamai-source-card {
      color: #111;
      background: #fff;
      box-shadow: none;
    }

    .islamai-source-card::before,
    .islamai-source-card__copy {
      display: none;
    }
  }
`;

// Links are built server-side from integers, but are checked again here so
// the component can never render a link to anywhere except these two sites.
const TRUSTED_LINK = /^https:\/\/(?:quran\.com|sunnah\.com)\/[A-Za-z0-9:\/-]+$/;
const GRADE_CLASSES = new Set(["sahih", "hasan", "daif", "fabricated", "other"]);
const ARABIC_DIGITS = "٠١٢٣٤٥٦٧٨٩";

function textValue(value) {
  return typeof value === "string" ? value.trim() : "";
}

function safeLink(value) {
  const link = textValue(value);
  return TRUSTED_LINK.test(link) ? link : "";
}

function positiveInteger(value) {
  return Number.isInteger(value) && value > 0 ? value : null;
}

function normalizeVerses(value) {
  if (!Array.isArray(value)) return [];
  return value.flatMap((verse) => {
    if (!verse || typeof verse !== "object") return [];
    const number = positiveInteger(verse.number);
    const text = textValue(verse.text);
    if (!number || !text) return [];
    return [{ number, text, arabic: textValue(verse.arabic) }];
  });
}

function arabicDigits(number) {
  return String(number).replace(/[0-9]/g, (digit) => ARABIC_DIGITS[Number(digit)]);
}

// Drawn as a styled circle rather than U+06DD, which only a few Quran fonts
// render as an enclosing ornament.
function AyahMarker({ number }) {
  return (
    <span className="islamai-ayah-marker" aria-label={`Verse ${number}`}>
      {arabicDigits(number)}
    </span>
  );
}

function normalizeBlocks(value) {
  if (!Array.isArray(value)) return [];

  return value.flatMap((candidate) => {
    if (!candidate || typeof candidate !== "object") return [];

    const kind = textValue(candidate.kind).toLowerCase();
    const text = textValue(candidate.text);
    if (!text) return [];

    if (kind === "markdown") {
      return [{ kind, text }];
    }

    if (!Object.hasOwn(CARD_VARIANTS, kind)) return [];

    const gradeClass = textValue(candidate.grade_class);
    return [
      {
        kind,
        text,
        title: textValue(candidate.title),
        locator: textValue(candidate.locator),
        grading: textValue(candidate.grading),
        source: positiveInteger(candidate.source),
        link: safeLink(candidate.url),
        gradeClass: GRADE_CLASSES.has(gradeClass) ? gradeClass : "",
        gradeLabel: textValue(candidate.grade_label),
        translation: textValue(candidate.translation),
        arabic: textValue(candidate.arabic),
        verses: normalizeVerses(candidate.verses),
        contextBefore: normalizeVerses(candidate.context_before),
        contextAfter: normalizeVerses(candidate.context_after),
      },
    ];
  });
}

function normalizeSources(value) {
  if (!Array.isArray(value)) return [];
  return value.flatMap((candidate) => {
    if (!candidate || typeof candidate !== "object") return [];
    const number = positiveInteger(candidate.number);
    const title = textValue(candidate.title);
    const locator = textValue(candidate.locator);
    if (!number || !title || !locator) return [];
    return [{ number, title, locator, link: safeLink(candidate.url) }];
  });
}

function useClipboard() {
  const resetTimer = useRef(null);
  const [status, setStatus] = useState("idle");

  useEffect(
    () => () => {
      if (resetTimer.current) window.clearTimeout(resetTimer.current);
    },
    []
  );

  const copy = async (text) => {
    try {
      if (!navigator.clipboard?.writeText) throw new Error("Clipboard unavailable");
      await navigator.clipboard.writeText(text);
      setStatus("copied");
    } catch {
      setStatus("failed");
    }
    if (resetTimer.current) window.clearTimeout(resetTimer.current);
    resetTimer.current = window.setTimeout(() => setStatus("idle"), 2000);
  };

  return [status, copy];
}

function StatusIcon({ status, Idle = Copy }) {
  if (status === "copied") return <Check aria-hidden="true" focusable="false" />;
  if (status === "failed") return <TriangleAlert aria-hidden="true" focusable="false" />;
  return <Idle aria-hidden="true" focusable="false" />;
}

function MarkdownBlock({ text }) {
  return (
    <div className="islamai-answer-prose">
      <Markdown allowHtml={false} renderMarkdown={true}>
        {text}
      </Markdown>
    </div>
  );
}

function ContextVerses({ verses, position }) {
  if (!verses.length) return null;
  return (
    <div
      className={`islamai-source-card__context islamai-source-card__context--${position}`}
      aria-label={position === "before" ? "Verses before" : "Verses after"}
    >
      {verses.map((verse) => (
        <p key={verse.number}>
          <span className="islamai-verse-number">{verse.number}</span>
          {verse.text}
        </p>
      ))}
    </div>
  );
}

function ArabicText({ block }) {
  const versesWithArabic = block.verses.filter((verse) => verse.arabic);
  if (versesWithArabic.length > 1 && versesWithArabic.length === block.verses.length) {
    return (
      <p className="islamai-source-card__arabic" lang="ar" dir="rtl">
        {versesWithArabic.map((verse) => (
          <React.Fragment key={verse.number}>
            {verse.arabic} <AyahMarker number={verse.number} />{" "}
          </React.Fragment>
        ))}
      </p>
    );
  }
  if (!block.arabic) return null;
  const single = block.verses.length === 1 ? block.verses[0].number : null;
  return (
    <p className="islamai-source-card__arabic" lang="ar" dir="rtl">
      {block.arabic}
      {single ? (
        <>
          {" "}
          <AyahMarker number={single} />
        </>
      ) : null}
    </p>
  );
}

function EnglishText({ block }) {
  if (block.verses.length > 1) {
    return (
      <blockquote className="islamai-source-card__quote">
        {block.verses.map((verse, verseIndex) => (
          <React.Fragment key={verse.number}>
            {verseIndex > 0 ? " " : null}
            <span className="islamai-verse-number">{verse.number}</span>
            {verse.text}
          </React.Fragment>
        ))}
      </blockquote>
    );
  }
  return <blockquote className="islamai-source-card__quote">{block.text}</blockquote>;
}

function SourceCard({ block, index }) {
  const variant = CARD_VARIANTS[block.kind];
  const { Icon } = variant;
  const labelId = useId();
  const captionId = useId();
  const menuId = useId();
  const [copyStatus, copy] = useClipboard();
  const [menuOpen, setMenuOpen] = useState(false);
  const [showContext, setShowContext] = useState(false);
  const [pointer, setPointer] = useState(DEFAULT_POINTER);

  const footerItems = useMemo(
    () => [block.title, block.locator, block.translation, block.grading].filter(Boolean),
    [block.title, block.locator, block.translation, block.grading]
  );
  const hasFooter = footerItems.length > 0;
  const footerText = footerItems.join(" · ");
  const englishText =
    block.verses.length > 1
      ? block.verses.map((verse) => `(${verse.number}) ${verse.text}`).join(" ")
      : block.text;
  const withArabic = block.arabic ? `${block.arabic}\n\n${englishText}` : englishText;
  const copyText = hasFooter ? `${withArabic}\n\n${footerText}` : withArabic;
  const citation = [block.title, block.locator].filter(Boolean).join(", ");
  const markdownQuote = [
    ...(block.arabic ? [`> ${block.arabic}`, ">"] : []),
    ...englishText.split("\n").map((line) => `> ${line}`),
    ...(citation ? [">", `> — *${citation}*${block.link ? ` ([source](${block.link}))` : ""}`] : []),
  ].join("\n");
  const hasContext = block.contextBefore.length > 0 || block.contextAfter.length > 0;

  const copyOptions = [
    { key: "cited", label: "Text with citation", text: copyText },
    { key: "text", label: "English text only", text: englishText },
    ...(block.arabic ? [{ key: "arabic", label: "Arabic text only", text: block.arabic }] : []),
    { key: "markdown", label: "Markdown quote", text: markdownQuote },
  ];

  const copyFromMenu = async (text) => {
    setMenuOpen(false);
    await copy(text);
  };

  const updateGlow = (event) => {
    if (event.pointerType && event.pointerType !== "mouse") return;
    const bounds = event.currentTarget.getBoundingClientRect();
    if (!bounds.width || !bounds.height) return;
    const x = Math.max(
      0,
      Math.min(100, ((event.clientX - bounds.left) / bounds.width) * 100)
    );
    const y = Math.max(
      0,
      Math.min(100, ((event.clientY - bounds.top) / bounds.height) * 100)
    );
    setPointer({ x, y });
  };

  const copyTarget = `${variant.label} passage${hasFooter ? " and citation" : ""}`;
  const copyLabel =
    copyStatus === "copied"
      ? `Copied ${copyTarget}`
      : copyStatus === "failed"
        ? `Could not copy ${copyTarget}`
        : `Copy ${copyTarget}`;
  const { gradeLabel } = block;

  return (
    <figure
      className={`${variant.className}${menuOpen ? " islamai-source-card--menu-open" : ""}`}
      aria-labelledby={labelId}
      aria-describedby={hasFooter ? captionId : undefined}
      onPointerMove={updateGlow}
      onPointerLeave={() => setPointer(DEFAULT_POINTER)}
      style={{
        "--islamai-glow-x": `${pointer.x}%`,
        "--islamai-glow-y": `${pointer.y}%`,
      }}
    >
      <div className="islamai-source-card__header">
        <div className="islamai-source-card__badges">
          {block.source ? (
            <span className="islamai-source-number" title={`Source ${block.source}`}>
              {block.source}
            </span>
          ) : null}
          <div className="islamai-source-card__kind" id={labelId}>
            <Icon aria-hidden="true" focusable="false" />
            <span>{variant.label}</span>
          </div>
          {gradeLabel && block.gradeClass ? (
            <span
              className={`islamai-grade islamai-grade--${block.gradeClass}`}
              title={block.grading}
            >
              {gradeLabel}
            </span>
          ) : null}
        </div>

        <div
          className="islamai-source-card__actions"
          onBlur={(event) => {
            if (!event.currentTarget.contains(event.relatedTarget)) setMenuOpen(false);
          }}
          onKeyDown={(event) => {
            if (event.key === "Escape") setMenuOpen(false);
          }}
        >
          {hasContext ? (
            <button
              className="islamai-source-card__copy"
              type="button"
              aria-expanded={showContext}
              onClick={() => setShowContext((value) => !value)}
              title="Show the surrounding verses"
            >
              <TextQuote aria-hidden="true" focusable="false" />
              <span>{showContext ? "Hide context" : "Context"}</span>
            </button>
          ) : null}
          {block.link ? (
            <a
              className="islamai-source-card__copy"
              href={block.link}
              target="_blank"
              rel="noopener noreferrer"
              title={`Verify ${citation} on ${block.kind === "quran" ? "quran.com" : "sunnah.com"}`}
            >
              <ExternalLink aria-hidden="true" focusable="false" />
              <span>Verify</span>
            </a>
          ) : null}
          <button
            className="islamai-source-card__copy"
            type="button"
            onClick={() => copy(copyText)}
            aria-label={copyLabel}
            aria-describedby={hasFooter ? captionId : undefined}
            title={copyLabel}
          >
            <StatusIcon status={copyStatus} />
            <span aria-live="polite">
              {copyStatus === "copied" ? "Copied" : copyStatus === "failed" ? "Retry" : "Copy"}
            </span>
          </button>
          <button
            className="islamai-source-card__copy"
            type="button"
            aria-haspopup="menu"
            aria-expanded={menuOpen}
            aria-controls={menuOpen ? menuId : undefined}
            aria-label="More copy options"
            title="More copy options"
            onClick={() => setMenuOpen((value) => !value)}
          >
            <ChevronDown aria-hidden="true" focusable="false" />
          </button>
          {menuOpen ? (
            <div className="islamai-source-card__menu" role="menu" id={menuId}>
              {copyOptions.map((option) => (
                <button
                  key={option.key}
                  type="button"
                  role="menuitem"
                  onClick={() => copyFromMenu(option.text)}
                >
                  <Copy aria-hidden="true" focusable="false" />
                  {option.label}
                </button>
              ))}
            </div>
          ) : null}
        </div>
      </div>

      {showContext ? <ContextVerses verses={block.contextBefore} position="before" /> : null}
      <ArabicText block={block} />
      <EnglishText block={block} />
      {showContext ? <ContextVerses verses={block.contextAfter} position="after" /> : null}

      {hasFooter ? (
        <figcaption className="islamai-source-card__footer" id={captionId}>
          {footerItems.map((item, itemIndex) => (
            <React.Fragment key={`${index}-${itemIndex}`}>
              {itemIndex > 0 ? <span aria-hidden="true">·</span> : null}
              <span>{item}</span>
            </React.Fragment>
          ))}
        </figcaption>
      ) : null}
    </figure>
  );
}

function SourcesList({ sources, copyText }) {
  const [copyStatus, copy] = useClipboard();
  if (!sources.length) return null;

  return (
    <aside className="islamai-answer-sources" aria-label="Sources used in this answer">
      <div className="islamai-answer-sources__header">
        <h4 className="islamai-answer-sources__title">
          <ListOrdered aria-hidden="true" focusable="false" />
          Sources
        </h4>
        {copyText ? (
          <button
            className="islamai-source-card__copy"
            type="button"
            onClick={() => copy(copyText)}
            title="Copy the whole answer with its sources as plain text"
          >
            <StatusIcon status={copyStatus} />
            <span aria-live="polite">
              {copyStatus === "copied"
                ? "Copied"
                : copyStatus === "failed"
                  ? "Retry"
                  : "Copy answer"}
            </span>
          </button>
        ) : null}
      </div>
      <ol>
        {sources.map((source) => (
          <li key={source.number}>
            <span className="islamai-source-number">{source.number}</span>
            <span>
              {source.title} · {source.locator}
            </span>
            {source.link ? (
              <a href={source.link} target="_blank" rel="noopener noreferrer">
                Verify
                <ExternalLink aria-hidden="true" focusable="false" />
              </a>
            ) : null}
          </li>
        ))}
      </ol>
    </aside>
  );
}

export default function AnswerView() {
  const blocks = normalizeBlocks(props?.blocks);
  const sources = normalizeSources(props?.sources);
  const copyText = textValue(props?.copyText);
  if (!blocks.length) return null;

  return (
    <>
      <style>{ANSWER_VIEW_STYLES}</style>
      <section className="islamai-answer-view" aria-label="IslamAI answer">
        {blocks.map((block, index) =>
          block.kind === "markdown" ? (
            <MarkdownBlock key={`markdown-${index}`} text={block.text} />
          ) : (
            <SourceCard key={`${block.kind}-${index}`} block={block} index={index} />
          )
        )}
        <SourcesList sources={sources} copyText={copyText} />
      </section>
    </>
  );
}
