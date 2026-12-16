# Dataset / Fuente 05 — arXiv, DOAJ, CrossRef y PDFs Propios

> **Decisión de uso:** Fuentes abiertas internacionales de **literatura científica revisada por pares y preprints**, todas verificadas `HTTP 200` sin API key, más soporte para documentos PDF locales del estudiante.

## 1. Comparativa verificada en vivo

| Fuente | Endpoint probado | Estado HTTP | Latencia | Cobertura y ventaja clave |
|---|---|---|---|---|
| **arXiv Atom API** | `https://export.arxiv.org/api/query?search_query=all:{q}&max_results=10` | `200 OK` | `0.69 s` | Preprints de CS, IA, ML, ingeniería y física con abstracts completos y categorías |
| **arXiv HTML Full-Text** | `https://arxiv.org/html/{id}` (probado con `2401.00001v1`) | **`200 OK`** | **`0.28 s`** | **Texto completo en HTML ligero (~153 KB)** sin necesidad de parsear PDFs pesados (disponible para papers recientes desde dic-2023) |
| **arXiv PDF Directo** | `https://arxiv.org/pdf/{id}.pdf` (probado con `2007.10900v2`) | `200 OK` | `0.72 s` | Binario PDF directo (~195 KB) como respaldo si el paper no tiene versión HTML |
| **DOAJ API** | `https://doaj.org/api/search/articles/{q}?pageSize=10` | `200 OK` | `0.79 s` | Revistas **Open Access revisadas por pares** (incluye español, inglés y revistas indexadas en LatAm) con abstracts completos |
| **CrossRef REST API** | `https://api.crossref.org/works?query={q}&rows=5&mailto=...` | `200 OK` | `0.72 s` | Cobertura masiva (1.8M+ trabajos), DOIs canónicos, metadatos de citas y editorial |
| **PDFs del estudiante** | Carga local / `POST /api/ingest/pdf` | Local | <0.5 s | Extrae texto de separatas, sílabos o tesis propias con `pypdf` y las integra al mismo espacio TF-IDF/NMF |

Muestras guardadas en `try/offgrid_research/sample_arxiv.xml`, `try/offgrid_research/sample_doaj.json` y `try/offgrid_research/sample_crossref.json`.

---

## 2. Reglas de uso, licencias y límites operativos

- **arXiv:** Política oficial solicita máximo **1 petición cada 3 segundos** y `User-Agent` claro. La mayoría de trabajos usan licencia arXiv non-exclusive o CC BY 4.0; almacenar siempre el identificador `arxiv_id`, autores y enlace canónico.
- **DOAJ:** Metadatos bajo CC0 y artículos bajo licencias Creative Commons (generalmente CC BY / CC BY-NC). Excelente sustituto programático de SciELO cuando el portal web de SciELO rechaza bots.
- **CrossRef:** Pool cortés (*polite pool*) gratuito al incluir `mailto=...` en la query o `User-Agent`. Nota empírica: **muchos registros de CrossRef no traen `abstract`** (`abstract: False` en 2 de los 3 primeros resultados probados); por ello se usa como conector secundario de enriquecimiento, nunca como única fuente de texto.
- **PDFs propios:** Limitar tamaño de carga en el MVP (ej. máximo 10 MB por PDF) para respetar los 512 MB de RAM de Render Free Tier y no saturar IndexedDB en el teléfono.
