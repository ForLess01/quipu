# Dataset 02 — Wikimedia Clickstream (Noviembre 2026)

> **Decisión de uso:** Dataset moderno de **transiciones reales de navegación en Wikipedia** (español e inglés, publicado el 3 de diciembre de 2026) que actualiza las probabilidades de salto entre artículos más allá del corte histórico de Wikispeedia (2014).

## 1. Ficha técnica verificada

| Campo | Valor verificado (15-Dic-2026) |
|---|---|
| **Origen oficial** | Wikimedia Foundation Analytics — `https://dumps.wikimedia.org/other/clickstream/2026-11/` |
| **Fecha de publicación del dump** | `03-Dec-2026` (correspondiente al tráfico real de noviembre 2026) |
| **Archivos verificados** | `clickstream-eswiki-2026-11.tsv.gz` (**42.05 MB**) · `clickstream-enwiki-2026-11.tsv.gz` (**440.88 MB**) |
| **Muestra descargada** | `try/offgrid_research/clickstream_es_50k.tsv` (primeras 50,000 filas de `eswiki`) |
| **Autenticación** | Ninguna (descarga pública directa vía HTTPS) |
| **Licencia** | **CC0 1.0 (Dominio Público)** — Wikimedia protege privacidad eliminando pares `(prev, curr)` con `n <= 10` clics mensuales |

---

## 2. Esquema y perfil de la muestra (`eswiki`, 50,000 filas)

| Columna | Tipo | Descripción |
|---|---|---|
| `prev` | string | Artículo de origen o categoría externa (`other-search`, `other-empty`, `other-internal`, `other-external`) |
| `curr` | string | Artículo de Wikipedia destino (espacios reemplazados por `_`) |
| `type` | enum | `link` (clic en hipervínculo interno entre dos artículos), `external` (entrada desde buscador/sitio externo), `other` (navegación no estándar/spoofed) |
| `n` | int | Número total de transiciones registradas durante el mes (> 10) |

**Distribución observada en las primeras 50,000 filas de `eswiki`:**
- `external`: **42,847** (85.7%) — tráfico entrante desde buscadores/redes.
- `link`: **7,104** (14.2%) — **transiciones internas reales artículo → artículo**.
- `other`: **49** (0.1%).

---

## 3. Cómo se integra en OFFGRID

1. **Filtrado obligatorio `type == "link"`:** Las filas `external` solo miden popularidad global, no navegación encadenada. Para precarga predictiva se conservan exclusivamente filas con `type == "link"`.
2. **Construcción de subgrafo liviano (Feature Store):** No se carga el archivo completo de 440 MB en el servidor de producción (Render tiene 512 MB RAM). Un script offline (`ml_pipelines/build_feature_store.py`) filtra el top-K de transiciones `link` para los dominios académicos y regionales (Perú, ingeniería, computación, ciencias) y lo serializa a Parquet comprimido (<5 MB).
3. **Actualización mensual natural (MLOps):** Como Wikimedia publica un dump nuevo cada mes (`2026-07` … `2026-11`), Clickstream ofrece una narrativa real de **Continuous Training (CT)** con ventanas temporales auténticas.

---

## 4. Gotchas y limitaciones

- **Sin encabezados en el TSV:** El archivo no incluye fila de cabecera; leer siempre con `names=["prev", "curr", "type", "n"]` y `quoting=3` (`csv.QUOTE_NONE`) porque los títulos de Wikipedia pueden contener comillas dobles sin escapar.
- **Sin sesiones ni metas:** A diferencia de Wikispeedia, Clickstream es agregado de 1 salto (pares Markovianos de orden 1), sin conocer la meta final del lector. Por eso **complementa** a Wikispeedia, no lo reemplaza.
