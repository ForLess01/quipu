# Dataset / Fuente 03 — Wikipedia Action API y REST API (EN & ES)

> **Decisión de uso:** Fuente troncal de **conocimiento enciclopédico completo y grafo real de hipervínculos internos** en inglés y español, ideal para lectura offline autocontenida y navegación multi-salto.

## 1. Endpoints verificados en vivo

| Operación | Endpoint verificado | Estado HTTP | Latencia | Tamaño muestra |
|---|---|---|---|---|
| **Búsqueda EN** | `https://en.wikipedia.org/w/api.php?action=query&list=search&srsearch={q}&srlimit=8&format=json` | `200 OK` | `0.72 s` | `2.26 KB` |
| **Búsqueda ES** | `https://es.wikipedia.org/w/api.php?action=query&list=search&srsearch={q}&srlimit=5&format=json` | `200 OK` | `0.65 s` | `2.24 KB` |
| **Extracto completo + enlaces + categorías** | `https://en.wikipedia.org/w/api.php?action=query&titles={t}&prop=extracts\|links\|categories&explaintext=1&pllimit=50&format=json` | `200 OK` | `0.60 s` | `5.92 KB` |
| **Resumen REST EN** | `https://en.wikipedia.org/api/rest_v1/page/summary/{title}` | `200 OK` | `0.59 s` | `1.70 KB` |
| **Resumen REST ES** | `https://es.wikipedia.org/api/rest_v1/page/summary/{title}` | `200 OK` | `0.42 s` | `2.44 KB` |

Muestras verificadas y cosechadas en `data/feature_store/academic_seed_corpus.parquet` (`30` docs EN + `17` docs ES, `100%` útiles) y `data/feature_store/peru_guided_catalog.json` (`15` artículos completos Perú/Altiplano, `566–771` palabras, promedio `8.4` enlaces internos en catálogo).

---

## 2. Campos aprovechables y licenciamiento

- **Campos clave:** `pageid`, `title`, `extract` (texto limpio listo para TF-IDF, NMF y lector offline sin scripts ni anuncios), `links` (lista real de artículos enlazados para el botón `Saved` vs `Requires Internet` del lector), `categories` (taxonomía semántica) y longitud real en bytes UTF-8.
- **Licencia:** **CC BY-SA 4.0** (permite descarga, almacenamiento local offline, redistribución y transformación siempre que se muestre atribución a Wikipedia y enlace a la revisión/URL original — requisito que el Lector de OFFGRID muestra en el pie de cada artículo).
- **Autenticación y política de uso:** No requiere API key. Obligatorio enviar cabecera `User-Agent` descriptiva con contacto (ej. `OFFGRID-Academic/1.0 (mailto:...)`) y evitar ráfagas concurrentes innecesarias (agrupar títulos separados por `|` en una sola llamada de hasta 20 títulos).

---

## 3. Riesgos y mitigaciones

- **Límites reales de MediaWiki `prop=extracts` y `prop=links` (verificados empíricamente el 15-Dic-2026):**
  1. **`exlimit=1` sin `exintro=1`:** Agrupar múltiples títulos (`titles=A|B|C`) con `prop=extracts` sin `exintro=1` hace que MediaWiki devuelva texto solo para el primer artículo y vacío para el resto. Para búsquedas agrupadas usar siempre **`exintro=1&exlimit=max`**; para descarga de artículos largos, consultar **1 artículo por petición** (con pausa cortés).
  2. **Tope duro `exchars <= 1200`:** El parámetro `exchars` está limitado por servidor a ~1,200 caracteres (~190 palabras). Para obtener artículos largos multipárrafo (~600–800 palabras), omitir `exchars` y recortar limpiamente por límite de párrafo en el backend.
  3. **Truncamiento alfabético de `pllimit=500`:** Páginas grandes como `Peru` superan los 500 enlaces; usar **`pltitles=T1|T2|...`** al verificar aristas dentro de un catálogo acotado para obtener recall del 100% en una sola petición.
- **Idioma de la consulta:** Si la consulta está en inglés, consultar `en.wikipedia.org`; si contiene términos en español o el usuario activa el filtro `ES + EN`, consultar ambos en paralelo (`asyncio.gather`) y deduplicar por tema.
