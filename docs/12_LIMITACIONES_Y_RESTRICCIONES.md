# 12 — Limitaciones, Restricciones y Fronteras del Sistema

> **Principio de transparencia técnica:** Un sistema profesional se define tanto por lo que hace como por las fronteras que declara explícitamente. Este documento establece todas las limitaciones técnicas, algorítmicas, de datos, de infraestructura y de alcance de **Quipu v1.0** para evitar promesas incumplibles durante la sustentación.

---

## 1. Limitaciones de datos y fuentes externas

| Restricción | Detalle real verificado | Cómo la gestiona Quipu |
|---|---|---|
| **Texto completo vs resumen en ALICIA y DOAJ** | La API de ALICIA–CONCYTEC devuelve metadatos completos, taxonomía OCDE y resúmenes (~1,400 chars), pero los enlaces Handle downstream (ej. DSpace PUCP) presentan retos anti-bot (`Anubis`). | Quipu **nunca evade protecciones anti-bot**. Guarda offline el resumen oficial y metadatos verificados, y etiqueta claramente `Offline Summary` + enlace Handle oficial para abrir el PDF con conexión (o subir el PDF manualmente). |
| **APIs con cuota bloqueada sin clave** | `OpenAlex`, `Semantic Scholar` y `CORE` devuelven `HTTP 429` sin API key; `SciELO` web devuelve `HTTP 403`; `Europe PMC` excede 15 s. | No forman parte del camino crítico. El motor opera con los **7 conectores sin clave verificados** (`Wikipedia`, `Wikibooks`, `arXiv`, `ALICIA`, `LA Referencia`, `DOAJ`, `CrossRef` + PDF local), dejando `OpenAlex` como conector opcional si se configura `OPENALEX_API_KEY`. |
| **Corte histórico de Wikispeedia** | Wikispeedia cubre 4,604 artículos de 2008–2014 (inglés). No refleja temas recientes como IA generativa o tesis peruanas 2025–2026. | Se utiliza exclusivamente para el modo **Ruta Guiada** y como benchmark temporal reproducible de Champion–Challenger; las consultas modernas usan los conectores en vivo y **Wikimedia Clickstream Nov 2026**. |
| **Sin búsqueda externa mientras no hay red** | En modo avión es físicamente imposible consultar Wikipedia/arXiv/ALICIA. | La barra de búsqueda cambia de forma automática y transparente a **Local Offline Search** sobre los paquetes guardados en IndexedDB y permite encolar consultas en `Pending`. |

### 1.1 Rate limits verificados de las 7 APIs activas (políticas oficiales + cabeceras HTTP reales)

| API activa | Límite verificado | Concurrencia | Cabecera HTTP real medida | Mitigación obligatoria en FastAPI |
|---|---|---|---|---|
| **arXiv Atom** | **1 req / 3 s** (~0.33 req/s — cuello de botella más estricto) | **1 conexión** | Sin `X-RateLimit` (Varnish/GFE) | `asyncio.Lock` + cooldown de 3 s + caché TTL 30 min (respetar `Retry-After`) |
| **DOAJ** | **~2 req/s** (ráfagas máx. 5) | 1–2 | `Server: cloudflare` (`DYNAMIC`) | Limitador `≤ 1.5 req/s` + caché TTL 30 min |
| **CrossRef Polite (`mailto=`)** | **3 req/s** en búsquedas (10 req/s en DOI único) | **3** | `x-rate-limit-limit: 3`, `interval: 1s`, `x-concurrency-limit: 3` | Incluir siempre `mailto=` + semáforo de 3 + caché TTL |
| **Wikipedia / Wikibooks** | Uso cortés sin tope numérico fijo **con `User-Agent` obligatorio** (sin `User-Agent`: throttling severo ~10 req/min) | Agrupada (`titles=A\|B\|C`) | `mw-api-ext` | `User-Agent` descriptivo + agrupar hasta 20 títulos por petición |
| **ALICIA–CONCYTEC / LA Referencia** | **Sin límite documentado ni cabecera `X-RateLimit`** (ambigüedad explícita) | Conservadora (`≤ 1 req/s`) | `nginx`, `Cache-Control: no-store` | Tratar como servicio institucional frágil: `≤ 1 req/s`, timeout `5 s`, caché TTL 30 min + fallback a Snapshot Cache |

**Regla de diseño anti-`429`:** Una búsqueda en Quipu dispara como máximo **1 petición por conector** (nunca bucles por artículo), protegida por **caché en memoria/DB con TTL de 30 minutos** y **limitador por conector** para que múltiples estudiantes en el aula compartiendo consulta no saturen ninguna API externa.

---

## 2. Limitaciones algorítmicas y de Machine Learning

1. **Sin LLM generativo ni embeddings pesados de PyTorch en el backend gratuito:**
   - **Restricción:** El contenedor de producción opera con `0.5–1.0 vCPU` y `512 MB–1 GB RAM` (sin GPU). Cargar modelos PyTorch/Transformers (>1.5 GB RAM) rompería la memoria o elevaría la latencia a >15 s por consulta.
   - **Compensación:** Se utiliza **Híbrido BM25 + TF-IDF bilingüe + TruncatedSVD** (`NDCG@5 = 0.5575` en BEIR/SciFact, latencia <150 ms, <120 MB RAM). Limitación honesta: la búsqueda léxica-latente puede perder sinónimos muy indirectos entre idiomas cuando la consulta solo viene en un idioma (se mitiga consultando términos normalizados en EN y ES en paralelo).
2. **Q-Learning tabular sobre clusters acotados ($K \in \{3,4,5\}$):**
   - **Restricción:** El espacio de estados $(2^K \times 4\text{ tramos de presupuesto})$ se mantiene compacto ($32$–$128$ estados) para garantizar convergencia en <150 ms por solicitud. No es Deep Q-Network (DQN) continuo.
   - **Límite empírico documentado:** Cuando el pool de documentos es muy pequeño o el ranking greedy ya cubre el 100% de los clusters y fuentes (como en *Offline ML Education*), Q-Learning empata con Greedy (`0.0%`). Su ventaja aparece de forma marcada cuando hay redundancia temática o restricción fuerte de bytes (`+3.4%` a `+15.9%`).
3. **Evaluación retrospectiva vs usuarios reales de la UNA Puno:**
   - Los experimentos de Wikispeedia (`7,549` rutas) y BEIR/SciFact (`300` consultas) prueban el desempeño offline con ground truth real, pero **aún no se cuenta con semanas de tráfico real de estudiantes de la UNA Puno**. Por ello el panel TI distingue estrictamente los entornos `Demo`, `Pilot` y `Production` y muestra `Waiting for evidence (<500 decisions)` en producción real.
4. **Puerta de cuarentena Isolation Forest:**
   - Detecta patrones estadísticos anómalos de sesión (ráfagas bot, duplicación masiva, clics fuera de catálogo), pero no sustituye la moderación humana frente a ataques adversariales lentos de bajo volumen; por eso trabaja en cascada junto a `UNIQUE(event_id)` y el umbral estadístico Champion–Challenger.

---

## 3. Limitaciones de dispositivos móviles y PWA (Chrome vs Safari)

- **Regla de 7 días de Safari/WebKit (iOS):** En iPhone/iPad, si el usuario abre Quipu en una pestaña normal de Safari y **no la instala en la Pantalla de Inicio**, iOS puede borrar IndexedDB y Cache Storage tras 7 días de inactividad. **Solución:** instruir instalación PWA y verificar cuota con `navigator.storage.estimate()`.
- **Cuota de disco del teléfono:** Los paquetes están acotados por diseño (tope configurable de hasta `25 MB` por paquete en el MVP y PDFs locales ≤ `10 MB`) para evitar `QuotaExceededError` en dispositivos con poco almacenamiento.
- **Sin sincronización automática en segundo plano en iOS:** WebKit no soporta Background Sync API de forma plena; por tanto, la sincronización de `Pending` y de telemetría opt-in se ejecuta **al abrir la app con conexión** o mediante acción explícita del usuario.

---

## 4. Restricciones de infraestructura en la nube y costos ($0)

- **Azure Container Apps (`Azure for Students`):**
  - El grant mensual siempre gratuito (`180k vCPU-s`, `360k GiB-s`, `2M reqs`) aplica con `minReplicas: 0` (cold start de 1–3 s). Para la sustentación se activará `minReplicas: 1` (0 s cold start) y se devolverá a `0` al finalizar para mantener el costo mensual en ~$0.
  - Compilación obligatoria para arquitectura **`linux/amd64`** (el equipo local de desarrollo es Apple M5 Pro `arm64`).
- **Supabase PostgreSQL Free (`sa-east-1`):** límite de `500 MB` de base de datos, `5 GB/mes` de egreso y pausa automática tras **7 días sin actividad**.
- **Vercel Free (Frontend PWA):** `100 GB` transferencia/mes, límite de funciones serverless (no usadas porque el backend corre en Azure Container Apps).
- **Dependencia de red de terceros en la demo:** Si alguna API externa cae durante la exposición, el backend aplica timeout de `5 s` por conector y activa el **Snapshot Cache** local para las 5 consultas pre-verificadas, indicándolo con transparencia en la interfaz.

---

## 5. Restricciones de privacidad, ética y licenciamiento

- **Sin cuentas estudiantiles ni PII:** No se solicitan nombres, correos, DNI, GPS ni IP para usar la aplicación ni para entrenar modelos.
- **Consentimiento opt-in estricto:** La telemetría viene desactivada por defecto; los apuntes locales y el texto libre de búsquedas nunca se transmiten al servidor.
- **Cumplimiento de licencias:** Todo contenido de Wikipedia/Wikibooks muestra atribución **CC BY-SA 4.0** y URL original; los trabajos de arXiv/DOAJ/ALICIA conservan autores, fuente e identificador canónico (`arXiv ID`, `DOI`, `Handle`).

---

## 6. Exclusiones explícitas fuera del alcance de v1.0 (Scope Guard)

Para entregar un producto sólido, desplegado y probado antes de la sustentación del **16 de diciembre de 2026**, quedan **explícitamente fuera de v1.0**:
- Predicción geográfica basada en GPS o mapas de cobertura celular por carretera.
- Sincronización P2P Bluetooth/Wi-Fi Direct entre teléfonos físicos.
- Descarga offline de videos o audio streaming.
- Chat generativo con LLMs, cuentas multi-dispositivo con login OAuth estudiantil o edición colaborativa de cursos desde la web.
