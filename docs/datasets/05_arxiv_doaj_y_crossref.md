# Dataset / Fuente 05 — arXiv, DOAJ, CrossRef y PDFs Propios

> **Decisión de uso:** Fuentes abiertas internacionales de **literatura científica revisada por pares y preprints**, todas verificadas `HTTP 200` sin API key, más soporte para documentos PDF locales del estudiante.

## 1. Comparativa verificada en vivo

| Fuente | Endpoint probado | Estado HTTP | Latencia | Cobertura y ventaja clave |
|---|---|---|---|---|
| **arXiv Atom API** | `https://export.arxiv.org/api/query?search_query=all:{q}&max_results=10` | `200 OK` | `0.69 s` | Preprints de CS, IA, ML, ingeniería y física con abstracts completos y categorías |
| **arXiv HTML Full-Text** | `https://arxiv.org/html/{id}` (probado con `2401.00001v1`) | **`200 OK`** | **`0.28 s`** | **Texto completo en HTML ligero (~153 KB)** sin necesidad de parsear PDFs pesados (disponible para papers recientes desde dic-2023) |
| **arXiv PDF Directo** | `https://arxiv.org/pdf/{id}.pdf` (probado con `2007.10900v2`) | `200 OK` | `0.72 s` | Binario PDF directo (~195 KB) como respaldo si el paper no tiene versión HTML |
| **DOAJ API** | `https://doaj.org/api/search/articles/{q}?pageSize=10` | `200 OK` | `0.79 s` | Revistas **Open Access revisadas por pares** (incluye español, inglés y revistas indexadas en LatAm) con abstracts completos |
| **CrossRef REST API** | `https://api.crossref.org/works?query={q}&filter=has-abstract:true&rows=5&mailto=...` | `200 OK` | `0.72 s` | Cobertura masiva (1.8M+ trabajos); el parámetro **`filter=has-abstract:true`** elevó la tasa de abstracts útiles de **`20%` a `95%`** (`19/20`, mediana `185` palabras) |
| **PDFs del estudiante** | Carga local / `POST /api/ingest/pdf` | Local | <0.5 s | Extrae texto de separatas, sílabos o tesis propias con `pypdf` y las integra al mismo espacio TF-IDF/NMF |

Muestras auditadas y persistidas en `data/feature_store/academic_seed_corpus.parquet` (`30` arXiv, `19` CrossRef, `9` DOAJ limpios EN+ES) y `data/feature_store/DATA_QUALITY_REPORT.json`.

---

## 2. Reglas de uso, licencias y límites operativos

- **arXiv:** Política oficial solicita máximo **1 petición cada 3 segundos** y `User-Agent` claro. Sonda empírica en 5 papers cosechados confirmó **`4/5` (`80%`)** con texto completo en `arxiv.org/html/{id}` (`89–202 KB`) y `1/5` (paper `2017`) con `404` resuelto limpiamente por fallback a abstract Atom. Almacenar siempre `arxiv_id`, autores y enlace canónico.
- **DOAJ:** Metadatos bajo CC0 y artículos Creative Commons (`100%` abstracts válidos, mediana `228` palabras). **Regla empírica:** DOAJ devuelve revistas multilingües (en la auditoría apareció `1` artículo en ruso `ru`), por lo que el conector debe filtrar explícitamente `lang in {"en", "es"}`.
- **CrossRef:** Pool cortés (*polite pool*) gratuito al incluir `mailto=...` (cabeceras reales: `3 req/s`, concurrencia `3`). **Regla obligatoria verificada:** sin filtro el `80%` llega sin abstract; incluir siempre **`&filter=has-abstract:true`** y limpiar etiquetas JATS XML (`<jats:p>`) eleva los resultados útiles al **`95%`**.
- **PDFs propios:** Limitar tamaño de carga en el MVP (máximo `10 MB` por PDF) para proteger la memoria del contenedor (`512 MB–1 GB`) y la cuota IndexedDB del teléfono.
