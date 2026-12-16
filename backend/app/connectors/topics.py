"""Curated topics and their server-side editorial queries (docs/10:47-56).

`topic_id` is the only reference to a topic; free text never reaches a connector (docs/06:158).
`query_en` is the editorial label of docs/10. `query_es` is a Spanish rendering of it used for
ES-language requests (docs/10 gives only the English labels; see the unit report).
"""

from __future__ import annotations

from dataclasses import dataclass

from app.connectors.models import Language


@dataclass(frozen=True)
class Topic:
    topic_id: str
    query_en: str
    query_es: str

    def query(self, lang: Language) -> str:
        return self.query_en if lang == "en" else self.query_es


TOPICS: dict[str, Topic] = {
    t.topic_id: t
    for t in (
        Topic(
            "quinoa_frost_altiplano",
            "AI and precision agriculture for quinoa frost in the Altiplano",
            "inteligencia artificial y agricultura de precisión para heladas de quinua en el Altiplano",
        ),
        Topic(
            "automation_peru",
            "Automation models applied in Peru",
            "modelos de automatización aplicados en Perú",
        ),
        Topic(
            "solar_andes",
            "Solar photovoltaic renewable energy in the High Andes",
            "energía solar fotovoltaica renovable en los Andes altos",
        ),
        Topic(
            "lake_titicaca_water",
            "Lake Titicaca water quality and pollution monitoring",
            "calidad del agua y monitoreo de contaminación del lago Titicaca",
        ),
        Topic(
            "offline_ml_education",
            "Machine learning for offline rural education",
            "aprendizaje automático para educación rural sin conexión",
        ),
    )
}
