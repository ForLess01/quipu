"""Bilingual (EN + ES) tokenisation and stopwords. Accents are normalised for matching."""

from __future__ import annotations

import re
import unicodedata

_TOKEN_RE = re.compile(r"(?u)\b\w\w+\b")

_EN = """
a about above after again against all am an and any are as at be because been before being below
between both but by can did do does doing down during each few for from further had has have having
he her here hers herself him himself his how i if in into is it its itself just me more most my
myself no nor not now of off on once only or other our ours ourselves out over own same she should
so some such than that the their theirs them themselves then there these they this those through to
too under until up very was we were what when where which while who whom why will with would you
your yours yourself yourselves also may however thus within without
"""

_ES = """
a al algo algunas algunos ante antes como con contra cual cuando de del desde donde durante e el ella
ellas ellos en entre era erais eran eras eres es esa esas ese eso esos esta estaba estado estamos
estan estar este esto estos fue fueron ha han has hasta hay la las le les lo los mas me mi mis mucho
muy nada ni no nos nosotros nuestra nuestro o os otra otros para pero poco por porque que quien se
sea ser si sin sobre su sus tambien te tiene tienen todo todos tu tus un una uno unos y ya yo
"""


def normalize_text(text: str) -> str:
    """Lowercase and strip diacritics (NFKD) so ``Él`` and ``el`` match."""
    decomposed = unicodedata.normalize("NFKD", text.casefold())
    return "".join(c for c in decomposed if not unicodedata.combining(c))


EN_STOPWORDS: frozenset[str] = frozenset(normalize_text(w) for w in _EN.split())
ES_STOPWORDS: frozenset[str] = frozenset(normalize_text(w) for w in _ES.split())
ALL_STOPWORDS: frozenset[str] = EN_STOPWORDS | ES_STOPWORDS


def tokenize(text: str, *, remove_stopwords: bool = True) -> list[str]:
    tokens = _TOKEN_RE.findall(normalize_text(text))
    if remove_stopwords:
        return [t for t in tokens if t not in ALL_STOPWORDS]
    return tokens
