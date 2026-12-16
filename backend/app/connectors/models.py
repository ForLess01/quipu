"""Shared connector models. Search requests only carry validated, closed-domain fields (docs/06:158)."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator

TopicId = Literal[
    "automation_peru",
    "lake_titicaca_water",
    "quinoa_frost_altiplano",
    "solar_andes",
    "offline_ml_education",
]
Language = Literal["en", "es"]
SourceName = Literal["wikipedia", "wikibooks", "arxiv", "alicia", "la_referencia", "doaj", "crossref"]
SourceStatusValue = Literal["live", "ttl_cache", "snapshot", "unavailable"]
SourceMode = Literal["live", "partial_fallback", "cached_fallback"]

ALL_SOURCES: tuple[str, ...] = (
    "wikipedia",
    "wikibooks",
    "arxiv",
    "alicia",
    "la_referencia",
    "doaj",
    "crossref",
)


class RawDoc(BaseModel):
    model_config = ConfigDict(frozen=True)

    source: SourceName
    source_id: str
    lang: Language
    title: str
    text: str = ""
    url: str | None = None


class SearchQuery(BaseModel):
    """The only four fields a federated search accepts; all required, none free text."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    topic_id: TopicId
    languages: tuple[Language, ...] = Field(min_length=1)
    sources: tuple[SourceName, ...] = Field(min_length=1)
    max_results: int = Field(ge=1, le=40)

    @field_validator("languages", "sources")
    @classmethod
    def _no_repeats(cls, value: tuple[str, ...]) -> tuple[str, ...]:
        if len(set(value)) != len(value):
            raise ValueError("repeated values")
        return value


class SourceStatus(BaseModel):
    source: SourceName
    status: SourceStatusValue


class SearchOutcome(BaseModel):
    source_mode: SourceMode
    source_status: list[SourceStatus]
    docs: list[RawDoc]
