# Dataset 01 — Wikispeedia (Stanford SNAP)

> **Decisión de uso:** Dataset principal de **referencia histórica y validación temporal** para predicción de navegación en grafos de conocimiento, pruebas de degradación por datos contaminados y validación del flujo Champion–Challenger.

## 1. Ficha técnica verificada

| Campo | Valor verificado (15-Dic-2026) |
|---|---|
| **Origen académico** | Stanford Network Analysis Project (SNAP) — West, Pineau & Precup (2009); West & Leskovec (2012) |
| **Fuente descargada** | Mirror reproducible usado en `OFFGRID_MVP_v2.md`: `https://raw.githubusercontent.com/plspeziali/Wikispeedia-BigData/main/dataset/` |
| **Ubicación local de prueba** | `try/offgrid_research/wikispeedia/` |
| **Archivos disponibles (`HTTP 200`)** | `paths_finished.tsv` (5.60 MB), `links.tsv` (3.11 MB), `categories.tsv` (284 KB) — Total: **8.98 MB** |
| **Archivos ausentes en el mirror (`HTTP 404`)** | `paths_unfinished.tsv`, `articles.tsv` (el conjunto de artículos se deriva directamente de `categories.tsv` y `links.tsv`) |
| **Rango temporal real** | `2008-08-18 21:29:32 UTC` hasta `2014-01-15 22:00:50 UTC` |
| **Licencia / uso** | Datos académicos públicos de investigación (SNAP / Wikipedia for Schools) |

---

## 2. Esquema y perfil estadístico real

Perfilado ejecutado con Python/Pandas (`try/offgrid_research/wikispeedia_profile.json`):

### 2.1 `paths_finished.tsv` (51,318 recorridos humanos)
- **Columnas:** `hashedIpAddress`, `timestamp` (Unix epoch), `durationInSec`, `path` (artículos separados por `;`, con `<` para retroceso), `rating` (1–5 o `NULL`).
- **Métricas clave:**
  - Mediana de longitud: **6 pasos** (media: `6.76`).
  - Mediana de duración: **107 s** (percentil 95: `413 s`).
  - Recorridos con retroceso (`<`): **17.53%** (`8,995` rutas).
  - Rutas cortas (`< 3` nodos): `809`.
  - Rutas válidas tras limpieza de transición inicial (`kept`): **50,490**.
  - Orígenes únicos: **4,134** · Metas únicas: **3,326**.
  - Rating presente: `55.54%` (`44.46%` es `NULL`).

### 2.2 `links.tsv` (119,882 aristas dirigidas)
- **Columnas:** `source`, `destination` (nombres URL-encoded de Wikipedia, ej. `Lake_Titicaca`, `%C3%81ed%C3%A1n_mac_Gabr%C3%A1in`).
- **Estructura del grafo:** `4,587` nodos origen, `4,135` nodos destino; mediana de grado de salida = **19 enlaces**; nodo hub máximo = `United_States` (294 salientes, 1,551 entrantes).
- **Caso de estudio Perú:** `Peru` tiene **93 enlaces salientes** y aparece como inicio en **19 rutas**.

### 2.3 `categories.tsv` (5,204 asignaciones)
- **Columnas:** `article`, `category` (jerarquía `subject.<Area>.<Subarea>...`).
- **Artículos categorizados:** `4,598` distribuidos en **15 áreas principales**: `Science` (1,122), `Geography` (1,084), `People` (689), `History` (545), `Everyday_life` (374), `Design_and_Technology` (254), `Countries` (229), `Citizenship` (224), `Language_and_literature` (196), `Religion` (134), `Music` (97), `Business_Studies` (88), `IT` (85), `Mathematics` (45), `Art` (38).

---

## 3. Hallazgos técnicos y gotchas reales

> [!WARNING]
> **Gotcha de parseo verificado en `paths_finished.tsv`:** La línea 1 (encabezado) separa los nombres de columnas con **espacios múltiples** (`hashedIpAddress   timestamp   durationInSec   path   rating`), mientras que las 51,318 filas de datos usan **tabuladores (`\t`)**. Usar `pd.read_csv(..., sep="\t")` sin `skiprows=1` falla con `KeyError: 'path'`. El cargador de producción debe pasar `skiprows=1` y nombres explícitos.

- **URL-encoding en títulos:** Artículos con acentos o símbolos vienen codificados (`%C3%81...`); normalizar con `urllib.parse.unquote` antes de cruzar con Wikipedia o mostrar en UI.
- **Límite de dominio:** Wikispeedia proviene de Wikipedia for Schools (4,604 artículos, corte 2007–2014). No cubre consultas contemporáneas como RPA o tesis peruanas recientes; por ello en OFFGRID v3 se complementa con conectores en vivo y Wikimedia Clickstream 2026.

---

## 4. Benchmark reproducible verificado (`OFFGRID_MVP_v2.md`)

Reproducido localmente con `node try/offgrid_research/wikispeedia/offgrid_v2_test.cjs --historico` sobre split cronológico estricto (`train = 35,406`, `val = 7,535`, `test = 7,549`):

| Escenario | Rutas acumuladas | Aciertos Top-5 (de 7,549) | Top-5 (%) | Ganancias / Pérdidas vs Base |
|---|---:|---:|---:|---|
| Base (Champion) | 35,406 | 4,854 | 64.30% | 0 / 0 |
| +100 rutas limpias | 35,506 | 4,853 | 64.29% | 3 / 4 (degrada levemente) |
| +500 rutas limpias | 35,906 | 4,854 | 64.30% | 13 / 13 (empate neto) |
| +1,000 rutas limpias | 36,406 | 4,868 | 64.49% | 29 / 15 |
| +5,000 rutas limpias | 40,406 | 4,894 | 64.83% | 118 / 78 |
| +7,535 rutas limpias | 42,941 | 4,921 | **65.19%** | **166 / 99** (+0.89 pp) |
| Lote duplicado 20× (fallo de ingesta) | 186,106 | 4,815 | **63.78%** | **278 / 317** (-0.52 pp) |

**Conclusión para el proyecto:** Este dataset demuestra con rigor matemático por qué el reentrenamiento ingenuo sin control de duplicados ni puerta Champion–Challenger degrada la experiencia en producción.
