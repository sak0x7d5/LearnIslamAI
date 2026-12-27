from __future__ import annotations

import json
import re
from typing import Any

from chainlit.data.sql_alchemy import SQLAlchemyDataLayer
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine
from sqlalchemy.orm import sessionmaker


ANSWER_VIEW_NAME = "AnswerView"
ANSWER_BLOCK_KINDS = {"markdown", "quran", "hadith"}
CARD_TEXT_FIELDS = ("title", "locator", "grading", "grade_label", "translation", "arabic")
GRADE_CLASSES = {"sahih", "hasan", "daif", "fabricated", "other"}
TRUSTED_LINK = re.compile(r"https://(?:quran\.com|sunnah\.com)/[A-Za-z0-9:/-]+")
MAX_COPY_TEXT = 50_000


def _positive_int(value: Any) -> int | None:
    if isinstance(value, int) and not isinstance(value, bool) and value > 0:
        return value
    return None


def _trusted_link(value: Any) -> str | None:
    return value if isinstance(value, str) and TRUSTED_LINK.fullmatch(value) else None


def _verses(value: Any) -> list[dict[str, Any]]:
    if not isinstance(value, list):
        return []
    verses: list[dict[str, Any]] = []
    for item in value:
        if not isinstance(item, dict):
            continue
        number, text = _positive_int(item.get("number")), item.get("text")
        if number is None or not isinstance(text, str) or not text.strip():
            continue
        verse: dict[str, Any] = {"number": number, "text": text.strip()}
        arabic = item.get("arabic")
        if isinstance(arabic, str) and arabic.strip():
            verse["arabic"] = arabic.strip()
        verses.append(verse)
    return verses


def _sources(value: Any) -> list[dict[str, Any]]:
    if not isinstance(value, list):
        return []
    sources: list[dict[str, Any]] = []
    for item in value:
        if not isinstance(item, dict):
            continue
        number = _positive_int(item.get("number"))
        title, locator = item.get("title"), item.get("locator")
        if number is None or not isinstance(title, str) or not isinstance(locator, str):
            continue
        source: dict[str, Any] = {"number": number, "title": title, "locator": locator}
        if link := _trusted_link(item.get("url")):
            source["url"] = link
        sources.append(source)
    return sources


def sanitize_answer_view_props(props: Any) -> dict[str, Any]:
    """Keep only the fixed, text-only AnswerView payload understood by the UI."""

    if not isinstance(props, dict) or not isinstance(props.get("blocks"), list):
        return {"blocks": []}

    blocks: list[dict[str, Any]] = []
    for candidate in props["blocks"]:
        if not isinstance(candidate, dict):
            continue
        kind = candidate.get("kind")
        text = candidate.get("text")
        if kind not in ANSWER_BLOCK_KINDS or not isinstance(text, str) or not text:
            continue

        block: dict[str, Any] = {"kind": kind, "text": text}
        if kind != "markdown":
            for field in CARD_TEXT_FIELDS:
                value = candidate.get(field)
                if isinstance(value, str) and value.strip():
                    block[field] = value.strip()
            if candidate.get("grade_class") in GRADE_CLASSES:
                block["grade_class"] = candidate["grade_class"]
            if source := _positive_int(candidate.get("source")):
                block["source"] = source
            if link := _trusted_link(candidate.get("url")):
                block["url"] = link
            for field in ("verses", "context_before", "context_after"):
                if verses := _verses(candidate.get(field)):
                    block[field] = verses
        blocks.append(block)

    sanitized: dict[str, Any] = {"blocks": blocks}
    if sources := _sources(props.get("sources")):
        sanitized["sources"] = sources
    copy_text = props.get("copyText")
    if isinstance(copy_text, str) and copy_text.strip():
        sanitized["copyText"] = copy_text[:MAX_COPY_TEXT]
    return sanitized


class IslamAIDataLayer(SQLAlchemyDataLayer):
    """Persist the text-only AnswerView without requiring external blob storage."""

    def __init__(
        self,
        conninfo: str,
        connect_args: dict[str, Any] | None = None,
        *,
        user_thread_limit: int = 1000,
        show_logger: bool = False,
    ) -> None:
        # Chainlit 2.10.1 otherwise emits a misleading warning that no elements
        # are persisted whenever blob storage is absent. AnswerView is stored
        # directly as text-only JSON, so no blob provider is necessary.
        self._conninfo = conninfo
        self.user_thread_limit = user_thread_limit
        self.show_logger = show_logger
        self.storage_provider = None
        self.engine = create_async_engine(conninfo, connect_args=connect_args or {})
        self.async_session = sessionmaker(
            bind=self.engine,
            expire_on_commit=False,
            class_=AsyncSession,
        )

    async def create_element(self, element: Any) -> None:
        if getattr(element, "type", None) != "custom" or element.name != ANSWER_VIEW_NAME:
            await super().create_element(element)
            return
        if not element.for_id:
            return

        props = sanitize_answer_view_props(getattr(element, "props", None))
        if not props["blocks"]:
            return

        parameters = {
            "id": element.id,
            "threadId": element.thread_id,
            "type": "custom",
            "chainlitKey": getattr(element, "chainlit_key", None),
            "name": ANSWER_VIEW_NAME,
            "display": "inline",
            "forId": element.for_id,
            "mime": "application/json",
            "props": json.dumps(props, ensure_ascii=False),
        }
        query = """
            INSERT INTO elements (
                "id", "threadId", "type", "chainlitKey", "name", "display",
                "forId", "mime", "props"
            ) VALUES (
                :id, :threadId, :type, :chainlitKey, :name, :display,
                :forId, :mime, :props
            )
            ON CONFLICT ("id") DO UPDATE SET
                "threadId" = excluded."threadId",
                "type" = excluded."type",
                "chainlitKey" = excluded."chainlitKey",
                "name" = excluded."name",
                "display" = excluded."display",
                "forId" = excluded."forId",
                "mime" = excluded."mime",
                "props" = excluded."props"
        """
        await self.execute_sql(query=query, parameters=parameters)

    async def get_all_user_threads(
        self,
        user_id: str | None = None,
        thread_id: str | None = None,
    ):
        threads = await super().get_all_user_threads(user_id=user_id, thread_id=thread_id)
        if not threads:
            return threads

        for thread in threads:
            for element in thread.get("elements", []):
                if element.get("type") != "custom" or element.get("name") != ANSWER_VIEW_NAME:
                    continue
                raw_props = element.get("props")
                if isinstance(raw_props, str):
                    try:
                        raw_props = json.loads(raw_props)
                    except json.JSONDecodeError:
                        raw_props = {}
                element["props"] = sanitize_answer_view_props(raw_props)
        return threads
