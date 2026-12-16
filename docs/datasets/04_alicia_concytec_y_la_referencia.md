# Dataset / Fuente 04 — ALICIA–CONCYTEC (Perú) y LA Referencia (LatAm)

> **Decisión de uso:** Conectores diferenciales de **investigación peruana y latinoamericana en acceso abierto**, verificados en vivo sin API key. Aportan tesis reales de universidades peruanas —incluyendo la **UNA Puno**— que ningún buscador genérico empaqueta automáticamente para estudio sin conexión.

## 1. Endpoints verificados en vivo

| Fuente | Endpoint VuFind API verificado | Estado HTTP | Latencia | Resultados reales |
|---|---|---|---|---|
| **ALICIA – CONCYTEC (Perú)** | `https://alicia.concytec.gob.pe/vufind/api/v1/search?lookfor=automatizacion+peru&limit=5&field[]=id&field[]=title&field[]=authors&field[]=subjects&field[]=urls&field[]=summary&field[]=institutions&field[]=publicationDates&field[]=languages` | **`200 OK`** | **`0.34 s`** | **2,487** registros |
| **ALICIA – Consulta UNA Puno** | `https://alicia.concytec.gob.pe/vufind/api/v1/search?lookfor=Universidad+Nacional+del+Altiplano+machine+learning&limit=3&field[]=id&field[]=title&field[]=institutions&field[]=urls&field[]=summary` | **`200 OK`** | **`0.37 s`** | **32** tesis de UNA Puno (`RNAP_...`) |
| **LA Referencia (Red LatAm)** | `https://www.lareferencia.info/vufind/api/v1/search?lookfor=automatizacion+peru&limit=3` | **`200 OK`** | **`1.08 s`** | **48** registros regionales |

Muestras cosechadas y auditadas en `data/feature_store/academic_seed_corpus.parquet` (`22` registros limpios de `LA Referencia`, mediana `256` palabras) y `data/feature_store/DATA_QUALITY_REPORT.json`.

> [!WARNING]
> **Inestabilidad intermitente verificada en vivo en ALICIA–CONCYTEC (15-Dic-2026):** Aunque `alicia.concytec.gob.pe` respondió `200 OK` en `0.34 s` a las `16:39 PET`, entre las `19:26` y `19:34 PET` falló con **5/5 timeouts consecutivos** incluso forzando IPv4. **Descubrimiento clave de resiliencia:** **`LA Referencia` (`www.lareferencia.info`)** es el agregador regional oficial de ALICIA y mantuvo **100% de disponibilidad**, devolviendo directamente **`292` tesis de la Universidad Nacional del Altiplano (UNA Puno)** y **`176` registros del Lago Titicaca (Autoridad Nacional del Agua, Perú)**. En Quipu, ALICIA y LA Referencia se consultan en paralelo con timeout estricto de `5 s` + Snapshot Fallback, garantizando cobertura peruana continua ante caídas estatales.

---

## 2. Esquema real verificado (ALICIA VuFind API)

Campos confirmados en la respuesta JSON de `sample_alicia_rich.json`:

| Campo | Ejemplo real devuelto | Utilidad en OFFGRID |
|---|---|---|
| `id` | `UUNI_60f0...`, `RNAP_d43c...` | Identificador único y prefijo de repositorio institucional |
| `title` | *"Hallazgos sobre la automatización del mercado laboral en Perú"* | Título normalizado para indexación y deduplicación |
| `summary` | Lista de strings (~1,404 caracteres de resumen científico) | **Texto académico real** para TF-IDF, NMF y lectura offline |
| `subjects` | `[["Mercado de trabajo--Perú"], ["https://purl.org/pe-repo/ocde/ford#5.02.01"]]` | Descriptores temáticos + taxonomía **OCDE** para jerarquía de subtemas |
| `institutions` | `["PUCP"]`, `["Universidad Nacional del Altiplano"]` | Faceta de origen institucional para diversidad de fuentes |
| `authors` / `publicationDates` / `languages` | Metadatos bibliográficos estructurados | Citación académica y filtro por idioma/año |
| `urls` | `[{"url": "http://hdl.handle.net/20.500.12404/21326"}]` | Enlace permanente Handle al repositorio universitario |

---

## 3. Restricciones reales verificadas (constancia obligatoria)

> [!CAUTION]
> **Bloqueo anti-bot en repositorios universitarios downstream (verificado):** Al seguir el enlace `http://hdl.handle.net/20.500.12404/21326` (DSpace PUCP), el servidor institucional devolvió un desafío anti-bot (`<title>Making sure you're not a bot!</title>` — Anubis proof-of-work). **Política de diseño:** OFFGRID **NUNCA** intenta evadir retos anti-bot ni hacer scraping automatizado de PDFs en servidores DSpace protegidos.

- **Qué guarda OFFGRID offline de ALICIA:** La ficha bibliográfica completa, autores, institución, descriptores OCDE y el **resumen completo (`summary`)** obtenidos legalmente desde la API oficial de CONCYTEC (`HTTP 200`), más el enlace Handle oficial para abrir el PDF manualmente cuando el estudiante recupere conexión (o cargarlo como PDF propio).
- **Duplicados verificados en ALICIA:** Durante la prueba de 10 resultados (`verify_pipeline.py`), ALICIA devolvió dos registros con el mismo título (*"Exploración del uso de modelos predictivos como apoyo a..."*). El normalizador de OFFGRID deduplica obligatoriamente por título normalizado antes de correr NMF/K-Means.
- **Stopwords en español:** Como ALICIA entrega contenido mayormente en español, el vectorizador TF-IDF aplica una lista combinada de *stopwords* **EN + ES** para evitar que los clusters se separen por idioma en lugar de por concepto.
