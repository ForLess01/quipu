# Dataset / Fuente 06 — Fuentes Bloqueadas, Limitadas y Constancia de Ambigüedades

> **Principio de honestidad técnica:** En ingeniería profesional no se asume que una API "debería funcionar". Este documento deja constancia explícita de las fuentes que fallaron, pidieron credenciales o presentaron bloqueos durante las pruebas reales del 15 de diciembre de 2026, junto con su plan de contingencia.

## 1. Fuentes probadas con bloqueo o limitación

| Fuente | Endpoint probado | Resultado real | Causa exacta verificada | Decisión de arquitectura |
|---|---|---|---|---|
| **OpenAlex API** | `https://api.openalex.org/works?search=...` (con y sin `mailto`) | **`HTTP 429 Too Many Requests`** (`0.58–0.72 s`) | Mensaje literal de la API: *"Insufficient budget. This request has no API key, so it counts against the free daily budget shared by everyone on your network's IP address, and that budget is used up ($0 remaining)"* | **Conector opcional:** se activa automáticamente solo si el equipo configura una API key gratuita en `OPENALEX_API_KEY`. Nunca es dependencia bloqueante del MVP. |
| **SciELO Search Web** | `https://search.scielo.org/?q=automatizacion+peru&format=json` | **`HTTP 403 Forbidden`** (`0.44 s`) | Protección anti-bot / WAF sobre el portal de búsqueda web | **No hacer scraping.** Se reemplaza con **DOAJ** + **LA Referencia** + **CrossRef**. |
| **SciELO ArticleMeta API** | `https://articlemeta.scielo.org/api/v1/journal/identifiers/?collection=per&limit=5` | `200 OK` (`0.81 s`) | Devuelve identificadores de revistas/colecciones, no búsqueda full-text por consulta libre | Útil solo para catálogos de revistas peruanas por lote, no para búsqueda interactiva en tiempo real. |
| **Semantic Scholar Graph API** | `https://api.semanticscholar.org/graph/v1/paper/search?...` | **`HTTP 429 Too Many Requests`** (`0.63 s`) | Pool anónimo saturado; exige solicitar API key oficial | Descartado del camino crítico; opcional con API key. |
| **CORE API v3** | `https://api.core.ac.uk/v3/search/works?q=...` | **`HTTP 429 Too Many Requests`** (`10.52 s`) | Cuota anónima bloqueada sin clave | Descartado; cubierto por arXiv + DOAJ + ALICIA. |
| **Europe PMC REST API** | `https://www.ebi.ac.uk/europepmc/webservices/rest/search?...` | **Timeout (>15 s)** (`15.75 s`) | Latencia excesiva para búsqueda interactiva síncrona y enfoque biomédico | Excluido del camino crítico síncrono. |
| **Descarga directa de PDFs en Handles DSpace (ALICIA)** | `http://hdl.handle.net/20.500.12404/21326` | Desafío anti-bot HTML (`Making sure you're not a bot!`) | Protección Anubis proof-of-work en repositorios universitarios individuales | **Nunca evadir.** Guardar metadatos + resumen de ALICIA API offline y ofrecer enlace externo oficial. |
| **Archivos faltantes en mirror Wikispeedia** | `paths_unfinished.tsv`, `articles.tsv` | **`HTTP 404`** | No están subidos en el mirror de GitHub referenciado | No bloquea: los 4,598 artículos se derivan de `categories.tsv` y `links.tsv`. |

---

## 2. Ambigüedades abiertas que deben mantenerse transparentes

1. **Tamaños reales de artículos externos vs proxy de bytes:** Mientras Wikipedia y arXiv HTML entregan el peso exacto en bytes antes de empaquetar, para resúmenes de ALICIA/DOAJ el peso offline real corresponde a la ficha JSON + resumen (~4–15 KB), no al PDF completo externo (que puede pesar 2–15 MB). La UI debe distinguir explícitamente **"Offline Summary Pack (KB)"** vs **"Full Article / Local PDF (MB)"** para no engañar al usuario ni a la docente.
2. **Estabilidad de APIs externas durante la exposición en vivo:** Cualquier API pública puede sufrir latencia o corte momentáneo el día de la sustentación. **Mitigación obligatoria:** mantener un **Snapshot Cache local / Feature Store semilla** pre-cosechado para consultas de demostración (ej. *"Automation models applied in Peru"*, *"Machine learning offline education"*, *"Peru → Lake Titicaca"*) con indicador transparente en UI (`Live Sources` vs `Cached Snapshot Fallback`).
