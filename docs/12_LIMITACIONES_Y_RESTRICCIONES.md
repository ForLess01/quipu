# 12 — Limitaciones, Restricciones y Fronteras del Sistema

> **Frontera de v1.0:** La búsqueda libre y su ranking son locales, incluso con conexión. La búsqueda federada ofrece únicamente los cinco temas curados del [contrato de API](06_CONTRATOS_API_Y_BASE_DE_DATOS.md#21-validación-y-degradación-de-búsqueda-y-paquetes).

---

## 1. Limitaciones de datos y fuentes externas

| Restricción | Detalle real verificado | Cómo la gestiona Quipu |
|---|---|---|
| **Texto completo vs resumen en ALICIA y DOAJ** | La API de ALICIA–CONCYTEC devuelve metadatos completos, taxonomía OCDE y resúmenes (~1,400 chars), pero los enlaces Handle downstream (ej. DSpace PUCP) presentan retos anti-bot (`Anubis`). | Quipu **nunca evade protecciones anti-bot**. Guarda offline el resumen oficial y metadatos verificados, y etiqueta claramente `Offline Summary` + enlace Handle oficial para abrir el PDF con conexión. El estudiante puede importar una copia propia solo en el dispositivo. |
| **APIs con cuota bloqueada sin clave** | `OpenAlex`, `Semantic Scholar` y `CORE` devuelven `HTTP 429` sin API key; `SciELO` web devuelve `HTTP 403`; `Europe PMC` excede 15 s. | No forman parte del camino crítico. El motor opera con los **7 conectores sin clave verificados** (`Wikipedia`, `Wikibooks`, `arXiv`, `ALICIA`, `LA Referencia`, `DOAJ`, `CrossRef` + PDF local), dejando `OpenAlex` como conector opcional si se configura `OPENALEX_API_KEY`. |
| **Corte histórico de Wikispeedia** | Wikispeedia cubre 4,604 artículos de 2008–2014 (inglés). No refleja temas recientes como IA generativa o tesis peruanas 2025–2026. | Se utiliza para el modo **Ruta Guiada** y como benchmark temporal reproducible de Champion–Challenger. El catálogo federado usa conectores en vivo; **Wikimedia Clickstream Nov 2026** aporta transiciones de navegación más recientes. |
| **Sin búsqueda externa mientras no hay red** | En modo avión no se consultan fuentes externas; el ranking de texto libre solo cubre contenido disponible en el dispositivo. | **Local Offline Search** busca en IndexedDB. `Pending` admite IDs de documentos y temas seleccionados explícitamente, no consultas libres. Al volver la conexión, el estudiante decide cuándo resolver la cola. |

### 1.1 Rate limits verificados de las 7 APIs activas (políticas oficiales + cabeceras HTTP reales)

| API activa | Límite verificado | Concurrencia | Cabecera HTTP real medida | Mitigación obligatoria en FastAPI |
|---|---|---|---|---|
| **arXiv Atom** | **1 req / 3 s** (~0.33 req/s — cuello de botella más estricto) | **1 conexión** | Sin `X-RateLimit` (Varnish/GFE) | `asyncio.Lock` + cooldown de 3 s + caché TTL 30 min (respetar `Retry-After`) |
| **DOAJ** | **~2 req/s** (ráfagas máx. 5) | 1–2 | `Server: cloudflare` (`DYNAMIC`) | Limitador `≤ 1.5 req/s` + filtro explícito `lang in {"en", "es"}` (descarta idiomas fuera de alcance como `ru`) + caché TTL 30 min |
| **CrossRef Polite (`mailto=`)** | **3 req/s** en búsquedas (10 req/s en DOI único) | **3** | `x-rate-limit-limit: 3`, `interval: 1s`, `x-concurrency-limit: 3` | Incluir siempre `mailto=` + **`filter=has-abstract:true`** (sube abstracts útiles de `20%` a `95%`) + semáforo de 3 + caché TTL |
| **Wikipedia / Wikibooks** | Uso cortés sin tope numérico fijo **con `User-Agent` obligatorio** | Agrupada (`exintro=1&exlimit=max`) o 1 req/artículo para texto largo | `mw-api-ext` | `User-Agent` descriptivo; respetar tope MediaWiki (`exlimit=1` sin `exintro=1`, `exchars<=1200`, usar `pltitles=` para grafos exactos); `Wikibooks` solo como auxiliar |
| **ALICIA–CONCYTEC / LA Referencia** | **Sin límite documentado ni cabecera `X-RateLimit`**; ALICIA presentó **5/5 timeouts en vivo (19:26–19:34 PET)** | Conservadora (`≤ 1 req/s`) | `nginx`, `Cache-Control: no-store` | Consultar ALICIA y **LA Referencia** (agregador estable con `292` tesis UNA Puno) en paralelo con timeout `5 s`, caché TTL 30 min + Snapshot Cache |

**Regla de diseño anti-`429`:** Una búsqueda federada dispara como máximo **1 petición por conector** (nunca bucles por artículo), protegida por **caché en memoria/DB con TTL de 30 minutos** y **limitador por conector**. Las consultas salientes se derivan del ID curado, no del texto del estudiante.

---

## 2. Limitaciones algorítmicas y de Machine Learning

1. **Sin LLM generativo ni embeddings pesados de PyTorch en el backend gratuito:**
   - **Restricción:** El contenedor de producción opera con `0.5–1.0 vCPU` y `512 MB–1 GB RAM` (sin GPU). Cargar modelos PyTorch/Transformers (>1.5 GB RAM) rompería la memoria o elevaría la latencia a >15 s por consulta.
   - **Compensación:** El backend usa **Híbrido BM25 + TF-IDF bilingüe + TruncatedSVD** para el corpus federado y los benchmarks (`NDCG@5 = 0.5575` en BEIR/SciFact, latencia <150 ms, <120 MB RAM). Puede perder sinónimos indirectos entre idiomas; para los temas federados se mitiga con términos curados EN/ES. Este benchmark no mide el ranking de texto libre en el dispositivo.
2. **Q-Learning tabular sobre clusters acotados ($K \in \{3,4,5\}$):**
   - **Restricción:** El espacio de estados $(2^K \times 4\text{ tramos de presupuesto})$ se mantiene compacto ($32$–$128$ estados) para garantizar convergencia en <150 ms por solicitud. No es Deep Q-Network (DQN) continuo.
   - **Límite empírico documentado:** Cuando el pool de documentos es muy pequeño o el ranking greedy ya cubre el 100% de los clusters y fuentes (como en *Offline ML Education*), Q-Learning empata con Greedy (`0.0%`). Su ventaja aparece de forma marcada cuando hay redundancia temática o restricción fuerte de bytes (`+3.4%` a `+15.9%`).
3. **Evaluación retrospectiva vs usuarios reales de la UNA Puno:**
   - Los experimentos de Wikispeedia (`7,549` rutas) y BEIR/SciFact (`300` consultas) prueban el desempeño offline con ground truth real, pero **aún no se cuenta con semanas de tráfico real de estudiantes de la UNA Puno**. Por ello el panel TI distingue estrictamente los entornos `Demo`, `Pilot` y `Production` y muestra `Waiting for evidence (<500 decisions)` en producción real.
4. **Puerta de cuarentena Isolation Forest:**
   - Detecta patrones anómalos de sesión, pero no sustituye la moderación humana ante ataques lentos. La ingesta cuenta intentos antes de deduplicar por evento y posición de sesión, dentro del entorno. El entrenamiento usa solo eventos únicos aceptados; el volumen de reintentos no aporta evidencia de promoción.

---

## 3. Limitaciones de dispositivos móviles y PWA (Chrome vs Safari)

- **Regla de 7 días de Safari/WebKit (iOS):** En iPhone/iPad, si el usuario abre Quipu en una pestaña normal de Safari y **no la instala en la Pantalla de Inicio**, iOS puede borrar IndexedDB y Cache Storage tras 7 días de inactividad. **Solución:** instruir instalación PWA y verificar cuota con `navigator.storage.estimate()`.
- **Cuota de disco del teléfono:** Cada paquete respeta el presupuesto elegido, el tope configurable de hasta `25 MB` (`25 000 000` bytes) y la cuota disponible. Los PDFs privados se importan localmente (≤ `10 MB`). Si no cabe un paquete, no sustituye la descarga anterior.
- **Sin depender de sincronización en segundo plano:** Al abrir la PWA con conexión se puede sincronizar la telemetría opt-in; `Pending` se resuelve por acción explícita del usuario. Una cosa no habilita la otra.

---

## 4. Restricciones de infraestructura en la nube y costos ($0)

- **Azure Container Apps (`Azure for Students`):**
  - El grant mensual siempre gratuito (`180k vCPU-s`, `360k GiB-s`, `2M reqs`) aplica con `minReplicas: 0` (cold start de 1–3 s). Para la sustentación se activará `minReplicas: 1` (0 s cold start) y se devolverá a `0` al finalizar para mantener el costo mensual en ~$0.
  - Compilación obligatoria para arquitectura **`linux/amd64`** (el equipo local de desarrollo es Apple M5 Pro `arm64`).
- **Supabase PostgreSQL Free (`sa-east-1`):** límite de `500 MB` de base de datos, `5 GB/mes` de egreso y pausa automática tras **7 días sin actividad**.
- **Vercel Free (Frontend PWA):** `100 GB` transferencia/mes, límite de funciones serverless (no usadas porque el backend corre en Azure Container Apps, con imagen `linux/amd64` publicada en GHCR).
- **Dependencia de terceros en la demo:** Timeout de `5 s` por conector. Una caída parcial conserva resultados útiles de otras fuentes y usa Snapshot Cache por fuente cuando existe; la respuesta informa `partial_fallback` o `cached_fallback` según la procedencia. Si hay fallos y no hay resultados utilizables, la PWA conserva la búsqueda local. El snapshot está acotado a los cinco temas del catálogo.
- **Toolchain:** Ejecutar `uv` desde `backend/` y `pnpm` desde `frontend/`, también en CI.

---

## 5. Restricciones de privacidad, ética y licenciamiento

- **Sin cuentas estudiantiles ni PII:** No se solicitan nombres, correos ni DNI. No se envían apuntes, texto libre, GPS ni IP en payloads de aplicación; tampoco se recopilan para logs, analítica ni entrenamiento. No se envían tokens, hashes, vectores o puntuaciones derivados de búsquedas libres. La planificación recibe IDs, no documentos ni textos del estudiante.
- **Consentimiento opt-in estricto:** `OFF` por defecto. Con permiso, los eventos se ordenan por `local_seq` dentro de un `session_token` efímero y usan `elapsed_ms` monotónico relativo para medir intervalos. `received_at` solo mide recepción. Al revocar, se purga el outbox no enviado.
- **Aislamiento y promoción:** Las ACL limitan todas las operaciones a `demo`, `pilot` o `prod`, incluidas cachés, manifiestos y lotes. Cada entorno tiene un solo activo. Un candidato sin piloto sano documentado o sin superar los filtros estadísticos no modifica `prod`; cada cambio de activo queda auditado según el [contrato de rollout](06_CONTRATOS_API_Y_BASE_DE_DATOS.md#23-salud-manifest-y-promoción).
- **Cumplimiento de licencias:** Todo contenido de Wikipedia/Wikibooks muestra atribución **CC BY-SA 4.0** y URL original; los trabajos de arXiv/DOAJ/ALICIA conservan autores, fuente e identificador canónico (`arXiv ID`, `DOI`, `Handle`).

---

## 6. Exclusiones explícitas fuera del alcance de v1.0 (Scope Guard)

Para entregar un producto sólido, desplegado y probado antes de la sustentación del **16 de diciembre de 2026**, quedan **explícitamente fuera de v1.0**:
- Predicción geográfica basada en GPS o mapas de cobertura celular por carretera.
- Sincronización P2P Bluetooth/Wi-Fi Direct entre teléfonos físicos.
- Descarga offline de videos o audio streaming.
- Chat generativo con LLMs, cuentas multi-dispositivo con login OAuth estudiantil o edición colaborativa de cursos desde la web.
