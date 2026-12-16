# Dataset 02 — Wikimedia Clickstream (Noviembre 2026)

> **Decisión de uso:** Dataset moderno de **transiciones reales de navegación en Wikipedia** (español e inglés, publicado el 3 de diciembre de 2026) que actualiza las probabilidades de salto entre artículos más allá del corte histórico de Wikispeedia (2014).

## 1. Ficha técnica verificada

| Campo | Valor verificado (15-Dic-2026) |
|---|---|
| **Origen oficial** | Wikimedia Foundation Analytics — `https://dumps.wikimedia.org/other/clickstream/2026-11/` |
| **Fecha de publicación del dump** | `03-Dec-2026` (correspondiente al tráfico real de noviembre 2026) |
| **Archivos verificados** | `clickstream-eswiki-2026-11.tsv.gz` (**42.05 MB**) · `clickstream-enwiki-2026-11.tsv.gz` (**440.88 MB**) |
| **Dump completo descargado y auditado** | `data/cache/clickstream-eswiki-2026-11.tsv.gz` (**42.05 MB**, ignorado por Git) → subgrafo limpio en `data/feature_store/clickstream_es_2026_11.parquet` (**1.17 MB**, `60,209` aristas, verificado con SHA-256 en `data/feature_store/manifest.json`) |
| **Autenticación** | Ninguna (descarga pública directa vía HTTPS) |
| **Licencia** | **CC0 1.0 (Dominio Público)** — Wikimedia protege privacidad eliminando pares `(prev, curr)` con `n <= 10` clics mensuales |

---

## 2. Esquema y perfil del dump completo (`eswiki`, 3,030,701 filas auditadas)

| Columna | Tipo | Descripción |
|---|---|---|
| `prev` | string | Artículo de origen o categoría externa (`other-search`, `other-empty`, `other-internal`, `other-external`) |
| `curr` | string | Artículo de Wikipedia destino (espacios reemplazados por `_`) |
| `type` | enum | `link` (clic en hipervínculo interno entre dos artículos), `external` (entrada desde buscador/sitio externo), `other` (navegación no estándar/spoofed) |
| `n` | int | Número total de transiciones registradas durante el mes (> 10) |

**Distribución real verificada sobre el archivo completo (`3,030,701` filas, `0` malformadas):**
- `link`: **1,581,094** (`52.17%`) — **transiciones internas reales artículo → artículo** (a diferencia de las primeras 50k filas que estaban sesgadas hacia `external`).
- `external`: **1,403,953** (`46.32%`) — tráfico entrante desde buscadores/redes.
- `other`: **45,654** (`1.51%`).
- **Aristas Perú / Altiplano / académicas encontradas:** **`12,209`** (preservadas al **100%** en el Feature Store).

---

## 3. Cómo se integra en Quipu

1. **Filtrado obligatorio `type == "link"`:** Las filas `external` solo miden popularidad global, no navegación encadenada. Para precarga predictiva se conservan exclusivamente filas con `type == "link"`.
2. **Construcción de subgrafo estratificado (Feature Store):** No se trunca por `head(60000)` global (error detectado en auditoría que descartaba `11,856` de `12,209` aristas de Perú). El pipeline preserva el **100% (`12,209`)** de las aristas Perú/Altiplano/académicas + el top `48,000` general (`n >= 150`), serializado en `data/feature_store/clickstream_es_2026_11.parquet` (**1.17 MB**, `60,209` aristas).
3. **Actualización mensual natural (MLOps):** Como Wikimedia publica un dump nuevo cada mes (`2026-07` … `2026-11`), Clickstream ofrece una narrativa real de **Continuous Training (CT)** con ventanas temporales auténticas.

---

## 4. Gotchas y limitaciones

- **Sin encabezados en el TSV:** El archivo no incluye fila de cabecera; leer siempre con `names=["prev", "curr", "type", "n"]` y `quoting=3` (`csv.QUOTE_NONE`) porque los títulos de Wikipedia pueden contener comillas dobles sin escapar.
- **Sin sesiones ni metas:** A diferencia de Wikispeedia, Clickstream es agregado de 1 salto (pares Markovianos de orden 1), sin conocer la meta final del lector. Por eso **complementa** a Wikispeedia, no lo reemplaza.
