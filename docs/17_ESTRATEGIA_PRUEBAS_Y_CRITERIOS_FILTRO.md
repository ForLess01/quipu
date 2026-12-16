# 17 — Estrategia Integral de Pruebas, Criterios de Calificación y Filtros Bloqueantes

> **Alcance:** 42 criterios de aceptación en siete capas: datos (6), ML/RL (10), API (7), seguridad (5), frontend (5), E2E (4) y operación (5). Cada ID puede requerir varios casos. La matriz especifica lo que se debe probar; el estado de ejecución se registra en [HANDOFF.md](../HANDOFF.md). Las verificaciones físicas y de infraestructura requieren evidencia propia.

Los comandos de backend se ejecutan desde `backend/` y los de frontend desde `frontend/`. Las rutas de datos y evidencias son relativas a la raíz del repositorio. En CI, reproducir las respuestas de terceros con datos fijos; medir disponibilidad real en monitoreo. No usar una respuesta en caché para afirmar que un conector está disponible.

---

## 1. Arquitectura de 7 Capas de Pruebas y Tipos de Filtro

| Capa | Qué protege | Herramienta exacta | Pipeline que bloquea | Severidad al fallar |
|---|---|---|---|---|
| **Capa 1 — Datos y Feature Store** | Calidad del corpus e integridad SHA-256 | `uv run pytest tests/test_data_quality.py` | `CI` y `CT` | `HARD BLOCKER` |
| **Capa 2 — Modelos ML / RL** | Recuperación, tópicos, clustering, anomalías, empaquetado y promoción | `uv run pytest tests -k 'ml_pipeline or gate or benchmark or anomaly'` | `CI` y `CT` | `HARD BLOCKER` / `REJECT` / `WAIT` |
| **Capa 3 — Contratos API, Rate Limits y Resiliencia** | Esquemas, conectores, PDFs y deduplicación | `uv run pytest tests/test_api_contracts.py` | `CI` | `HARD BLOCKER` |
| **Capa 4 — Seguridad, Roles y Privacidad** | Protección `/admin`, consentimiento y ausencia de PII | `uv run pytest tests/test_security_privacy.py` | `CI` | `HARD BLOCKER` |
| **Capa 5 — Calidad de Código, Build PWA e Idioma** | Lint Python, TypeScript estricto, bundle Vite/PWA, 100% UI en inglés y responsive | `uv run ruff check .` · `pnpm tsc --noEmit` · `pnpm build` | `CI` | `HARD BLOCKER` |
| **Capa 6 — E2E Offline Real e Integridad SHA-256** | Modo avión real (`context.setOffline(true)`), recarga en frío, IndexedDB y detección de 1 byte corrupto | `pnpm exec playwright test` | `CI` | `HARD BLOCKER` |
| **Capa 7 — Despliegue, Caos Controlado y Monitoreo** | Smoke `/api/health`, PR roto bloqueado, lote 20× rechazado, Rollback auditado y latencia | GitHub Actions (`ci`, `cd`, `ct_retrain`, `monitoring`) | `CD` / `CT` / `Monitoring` | `BLOCK ROLLOUT` / `ALERT` |

---

## 2. Matriz Detallada de Pruebas y Criterios de Filtro

### Capa 1 — Calidad de Datos y Feature Store (`test_data_quality.py`)

| ID | Prueba | Entrada / Fuente verificada | Criterio exacto de filtro (`PASS`) | Acción si falla |
|---|---|---|---|---|
| `T-DATA-01` | Integridad criptográfica del Feature Store | `data/feature_store/manifest.json` y `PROMOTED_HF_QUALITY_AUDIT.json` | Verificar archivos obligatorios, tamaño y `SHA-256` de cada entrada. Rechazar manifiesto vacío, ruta externa, archivo ausente y alteración de un byte | `BLOCK` en `CI` y `CT` |
| `T-DATA-02` | Integridad de corpus semilla multi-fuente | `academic_seed_corpus.parquet` | `n >= 100` docs; `0` vacíos (`word_count >= 15`); `0` duplicados por `(domain, norm_title)`; `100%` en `lang in {"en", "es"}`; `5/5` dominios con `>= 15` docs | `BLOCK` en `CI` y `CT` |
| `T-DATA-03` | Integridad del catálogo guiado Perú (15 arts.) | `peru_guided_catalog.json` | Exactamente `15` artículos; `min_words >= 400`; promedio `links_in_catalog >= 5.0`; `SHA-256` válido en `15/15` | `BLOCK` en `CI` |
| `T-DATA-04` | Cobertura Perú en Clickstream ES 2026-11 | `clickstream_es_2026_11.parquet` | `n >= 50,000` aristas `link`; `>= 10,000` aristas Perú/Altiplano/académicas; `0` nulos; `min(n) >= 10` | `BLOCK` en `CI` y `CT` |
| `T-DATA-05` | Limpieza de benchmarks IR promovidos | `data/raw/scifact/`, `data/raw/nanoscidocs/`, `data/raw/messirve_pe/` | `0` `qrels` huérfanos; `0` mojibake; `0` cadenas de rechazo/alucinación LLM (`"please provide"`) en `NanoSCIDOCS_es`; `0` vacíos en `SciFact` y `NanoSCIDOCS` | `BLOCK` en `CI` |
| `T-DATA-06` | Carga segura de Wikispeedia (gotcha de cabecera) | `data/raw/wikispeedia/paths_finished.tsv` | `len(paths) == 51,318`; columnas exactas `["ip","ts","dur","path","rating"]`; `>= 50,000` rutas válidas | `BLOCK` en `CI` y `CT` |

---

### Capa 2 — Evaluación de Modelos ML, RL y Puerta Champion–Challenger (`test_ml_pipeline.py`)

| ID | Prueba | Escenario / Dataset | Criterio exacto de calificación / filtro (`PASS`) | Acción si falla |
|---|---|---|---|---|
| `T-ML-01` | Ranking Híbrido `0.80 BM25 + 0.15 TF-IDF + 0.05 SVD` en inglés científico | `BEIR / SciFact` (`5,183` docs, `300` test queries) | **`NDCG@5 >= 0.55`** (esperado `~0.64`) **Y** `NDCG@5(Hybrid) > NDCG@5(TF-IDF)` | `BLOCK` en `CI` y `CT` |
| `T-ML-02` | Ranking híbrido bilingüe | `NanoSCIDOCS_es` saneado (50 consultas) + `MESSIRVE/pe` (muestra fija de 500; registrar selección y semilla) | `NDCG@5(Hybrid) > NDCG@5(TF-IDF)` en ambos y `MRR@5(Hybrid) >= MRR@5(BM25)` en `NanoSCIDOCS_es` | `BLOCK` en `CI` y `CT` |
| `T-ML-03` | Tópicos `NMF` bilingües interpretables | Corpus semilla multi-fuente `EN + ES` | Convergencia finita; `0` stopwords `EN` o `ES` en los `top-4` términos de cada tópico; matriz $W \ge 0, H \ge 0$ | `BLOCK` en `CI` |
| `T-ML-04` | Clustering `K-Means` auto-K + `Ward` jerárquico | Wikispeedia (`k=20`) + consulta multi-fuente en vivo (`K in {3,4,5}`) | Wikispeedia `Silhouette >= 0.90`; en vivo selecciona exactamente el $K$ con mayor Silhouette y produce árbol `Ward` válido con todos los documentos | `BLOCK` en `CI` |
| `T-ML-05` | Cuarentena `Isolation Forest` (sesiones humanas reales + ataques) | `300` sesiones humanas Wikispeedia (train) / `200` held-out reales + `40` ataques (replay 20×, bots `<0.8 s/paso`, enlaces forjados) con `log1p` dwell-time | **`ROC-AUC >= 0.98`**, **`Recall_ataques >= 95%`** y **`FP_humanos <= 2.0%`** | `BLOCK` en `CI` y `CT` |
| `T-ML-06` | Empaquetador `Q-Learning MDP` vs baseline `Greedy` | 5 dominios demo bajo presupuestos estrictos (`20 KB`, `40 KB`, `100 KB`) | En `5/5` dominios: **`bytes_used <= budget_bytes`** (estricto), `0` duplicados en el paquete, **`topics_covered(RL) >= topics_covered(Greedy)`** y tiempo de planificación `< 500 ms` | `BLOCK` en `CI` |
| `T-ML-07` | Filtro Champion–Challenger: **lote insuficiente** | Lote limpio con `N = 250` decisiones (< 500) | Veredicto exacto **`WAIT`** (`promoted == False`), motivo explícito `"insufficient_samples"` | `BLOCK` en `CI` y `CT` |
| `T-ML-08` | Lote envenenado 20× | Veinte copias del mismo lote en la misma ventana: 19/20 duplicados | **`REJECT`** por contaminación. No entrenar con copias ni modificar el Champion. Distinguir del ensayo retrospectivo que mide el daño sin defensas | `BLOCK` en `CI` y `CT` |
| `T-ML-09` | Candidato elegible | Probar valores frontera y una mejora suficiente con evidencia completa, incluyendo el caso de varios fallos simultáneos | **`PROPOSE_PILOT`** sin cambiar producción. Solo una operación posterior con piloto sano, autorizada y auditada, puede producir **`PROMOTE`** | `BLOCK` en `CI` y `CT` |
| `T-ML-10` | **Rollback determinista en 1 clic** | Release activo `v1.1` con padre estable `v1.0` | `POST /api/admin/rollback` restaura `active_release == v1.0`, marca `v1.1` como `rolled_back` y escribe entrada auditable en `admin_audit_log` | `BLOCK` en `CI` |

---

### Capa 3 — Contratos API, Rate Limits y Resiliencia (`test_api_contracts.py`)

| ID | Prueba | Escenario simulado / real | Criterio exacto de filtro (`PASS`) | Acción si falla |
|---|---|---|---|---|
| `T-API-01` | Contrato `/api/health` y `/api/manifest/latest` | Cliente de prueba con versión activa compatible y DB disponible | `HTTP 200`; salud: `app_version`, `active_release`, `catalog_version`, `db_ok == true`; manifiesto: `release_id == active_release`, mismo catálogo, `artifact_sha256`, `compatible == true`. Repetir con cliente incompatible y verificar `compatible == false` | `BLOCK` en `CI` y `CD` |
| `T-API-02` | Flujo `search → plan → download` | Tema seleccionado `topic_id=automation_peru`, IDs del resultado y presupuesto | `HTTP 200` en los 3 endpoints; tamaño real dentro del presupuesto, `manifest_sha256` y `sha256` por archivo válidos. Rechazar IDs ajenos al resultado y texto libre | `BLOCK` en `CI` |
| `T-API-03` | Respeto de rate limit **arXiv (`1 req / 3 s`)** y caché TTL 30 min | 2 llamadas consecutivas con la misma consulta + 2 consultas distintas | La 2.ª llamada idéntica devuelve desde caché (`0` requests HTTP externos); 2 consultas distintas espacian llamadas externas `>= 3.0 s` | `BLOCK` en `CI` |
| `T-API-04` | Resiliencia ante caída de ALICIA | Simular timeout a los 5 s con y sin otras fuentes solicitadas y respaldo | En `< 6 s`: `200` con `partial_fallback` si hay resultados vivos o TTL y alguna fuente caída; `200` con `cached_fallback` si solo hay snapshot; `503` ante fallos sin resultados ni respaldo. Nunca ampliar las fuentes o idiomas elegidos | `BLOCK` en `CI` |
| `T-API-05` | Reglas de conectores (`CrossRef`, `DOAJ`, `Wikipedia`) | Inspección de parámetros construidos por conectores | `CrossRef` incluye `mailto=` y `filter=has-abstract:true`; `DOAJ` filtra `lang in {"en","es"}`; `Wikipedia` envía `User-Agent` descriptivo y `exintro=1&exlimit=max` en lotes | `BLOCK` en `CI` |
| `T-API-06` | Ingesta editorial de PDFs (`POST /api/ingest/pdf`) | Con permisos de editor: PDF válido, archivo `> 10 MB` y contenido corrupto o no PDF. Repetir sin autorización | `200` con `word_count > 0` y `sha256`, `413` y `400/422` respectivamente, sin traza interna. Sin autorización: `401/403` y ningún documento incorporado | `BLOCK` en `CI` |
| `T-API-07` | Sincronización idempotente y tiempo de lectura offline | Reenviar el mismo `event_id` tres veces; sincronizar también dos eventos diferentes de la misma sesión, recibidos juntos, con `elapsed_ms` 2000 y 12000 | Primera entrega aceptada y dos respuestas `already_received` con una sola fila por ID. Intervalo de lectura de 10 s por secuencia local, nunca por recepción. Rechazar tiempos negativos y aislar secuencias inconsistentes | `BLOCK` en `CI` |

---

### Capa 4 — Seguridad, Roles y Privacidad (`test_security_privacy.py`)

| ID | Prueba | Escenario adversarial | Criterio exacto de filtro (`PASS`) | Acción si falla |
|---|---|---|---|---|
| `T-SEC-01` | Bloqueo de endpoints `/api/admin/*` sin autorización | `GET /api/admin/overview`, `POST /api/admin/ct/run`, `POST /api/admin/rollout`, `POST /api/admin/rollback` sin `X-Admin-Key`, con clave incorrecta o ajena al entorno | **`HTTP 401` o `403`** en todos los endpoints administrativos, comparación en tiempo constante y sin mutaciones | `BLOCK` en `CI` |
| `T-SEC-02` | Separación de entornos `demo` vs `prod` | Enviar evento con `environment="demo"` y pedir evaluación `prod` | `0` eventos de `demo` se mezclan en el conjunto de entrenamiento o evaluación de `prod` | `BLOCK` en `CI` y `CT` |
| `T-SEC-03` | Privacidad de búsqueda y telemetría | Introducir texto señuelo en búsqueda local y notas; inspeccionar tráfico, logs y persistencia. Probar `query`, `raw_query`, `notes`, `ip_address`, `gps`, `email` y temas fuera de catálogo | Sin transmisión del señuelo ni de identificadores derivados del texto. Rechazar entradas prohibidas sin reflejar su contenido ni consultar proveedores. Solo una selección explícita permite enviar un `topic_id` válido | `BLOCK` en `CI` |
| `T-SEC-04` | Consentimiento opt-in obligatorio | Enviar lote con `consent_version=""` o sin consentimiento válido | `HTTP 422` / `rejected_permanent`; `0` filas insertadas | `BLOCK` en `CI` |
| `T-SEC-05` | Higiene de secretos y repositorio | Escaneo de árbol Git (`git ls-files`) | `0` archivos `.env`, `.pem`, `.key`, `.atl/`, `.engram/`, `graphify-out/`, `package-lock.json` o `yarn.lock` rastreados | `BLOCK` en `CI` |

---

### Capa 5 — Calidad de Código, Build PWA, Idioma 100% Inglés y UX (`CI Frontend + Backend`)

| ID | Prueba | Comando exacto | Criterio exacto de filtro (`PASS`) | Acción si falla |
|---|---|---|---|---|
| `T-FE-01` | Linting Python estricto | `cd backend && uv run ruff check .` | Exit code `0` (`0` errores de lint) | `BLOCK` en `CI` |
| `T-FE-02` | Tipado estricto TypeScript y Build PWA | `cd frontend && pnpm tsc --noEmit && pnpm build` | Exit code `0`; genera `dist/sw.js` (Service Worker) y `dist/manifest.webmanifest` con íconos Quipu #10 (`192`, `512`) | `BLOCK` en `CI` |
| `T-FE-03` | Auditoría automática **100% UI en inglés** (rúbrica 3 pts) | Script/test de escaneo sobre componentes UI (`frontend/src/`) | `0` cadenas de navegación, botones, headers o mensajes de estado en español; contenido académico de documentos mantiene etiqueta `EN`/`ES` | `BLOCK` en `CI` |
| `T-FE-04` | Separación de roles (`skills/quipu-role-ux/SKILL.md`) | Test de renderizado DOM de vista Estudiante por defecto | En vista Estudiante (con `AI Inspector` apagado): `0` términos de jerga ML (`Silhouette`, `NMF`, `McNemar`, `Isolation Forest`, `Q-Learning`) visibles; telemetría `OFF` por defecto en `Settings` | `BLOCK` en `CI` |
| `T-FE-05` | Responsive móvil real (`375×812`) sin desbordamiento | Playwright viewport `375×812` y `1280×800` | `document.documentElement.scrollWidth <= window.innerWidth` en todas las pantallas principales y controles táctiles móviles `>= 48×48 px` con separación `>= 8 px` | `BLOCK` en `CI` |

---

### Capa 6 — Pruebas E2E Offline Reales e Integridad Criptográfica (`Playwright`)

| ID | Prueba | Secuencia automatizada (`pnpm exec playwright test`) | Criterio exacto de filtro (`PASS`) | Acción si falla |
|---|---|---|---|---|
| `T-E2E-01` | Descarga atómica, desconexión y reapertura | Descargar `Peru → Lake Titicaca`, esperar `Ready Offline`, cortar la red, cerrar y reabrir el navegador con el mismo perfil persistente sin conexión antes de navegar. Abrir primero un artículo nunca leído y después todos los demás | El shell abre sin red; cada documento completo se muestra en **`< 300 ms`** desde su selección. Una descarga interrumpida o sin cuota conserva el paquete previo. Una recarga aislada no acredita la reapertura física de `T-OPS-05` | `BLOCK` en `CI` |
| `T-E2E-02` | Apuntes locales y enlaces `Requires Internet` → `Pending` | Estando en **`setOffline(true)`**: escribir una nota en `Study Notes`, recargar la página y pulsar un enlace rotulado `Requires Internet` → `Save to Pending Queue`. | La nota persiste intacta tras `reload()` en IndexedDB; el enlace aparece en `Pending` con estado `pending` y `0` peticiones de red salientes | `BLOCK` en `CI` |
| `T-E2E-03` | Detección de corrupción de **1 byte en IndexedDB (`SHA-256`)** | Desde `page.evaluate()`, modificar 1 carácter del `content_md` guardado en `offgrid_db_v1.documents` y pulsar **`Verify Integrity (SHA-256)`** en `Library`. | La UI marca el paquete/archivo con estado explícito **`Integrity Mismatch`** y **no** lo reporta como válido | `BLOCK` en `CI` |
| `T-E2E-04` | Privacidad de telemetría en cliente | Verificar `Settings` recién abierta la app y tras apagar el interruptor | Interruptor `Share anonymized telemetry` inicia en **`OFF`**; al desactivarlo, `telemetry_outbox` queda con **`0` registros** | `BLOCK` en `CI` |

---

### Capa 7 — Pipelines Automatizados, Despliegue y Pruebas de Caos en Vivo (`GitHub Actions`)

| ID | Prueba | Pipeline / Entorno | Criterio exacto de filtro (`PASS`) | Acción si falla |
|---|---|---|---|---|
| `T-OPS-01` | Bloqueo real de Pull Request defectuoso *(evidencia de rúbrica)* | Rama de prueba con fallo controlado → PR hacia `main` (`ci.yml`) | `ci.yml` termina en rojo (`failure`) y **bloquea el merge**; al revertir/corregir, vuelve a verde (`success`) | Requerido para calificación 2/2 pts de CI |
| `T-OPS-02` | Despliegue automático y verificación post-deploy (`cd.yml`) | Push a `main` → build imagen `linux/amd64` en `ghcr.io` → Azure Container Apps + Vercel | `GET https://<backend>/api/health` responde `HTTP 200` con `db_ok: true` y `GET https://<frontend>` responde `HTTP 200` con `manifest.webmanifest` | `FAIL CD` y conservar revisión estable previa |
| `T-OPS-03` | Ciclo CT controlado: lote limpio vs lote envenenado (`ct_retrain.yml`) | `workflow_dispatch` con `batch_type=clean` y luego `batch_type=poisoned` | `clean` genera artefacto JSON auditable y evalúa compuertas; `poisoned` produce veredicto **`REJECT`** con `0` cambios en el Champion activo | `BLOCK PROMOTE` |
| `T-OPS-04` | Monitoreo programado de disponibilidad y latencia (`monitoring.yml`) | Cron cada 6 h + ejecución manual | `GET /api/health` devuelve `HTTP 200`, `db_ok == true` y latencia `< 3,000 ms` (incluyendo cold start controlado) | Marca run en rojo / alerta |
| `T-OPS-05` | Prueba física en celular real | Escanear QR de Vercel, descargar paquete, activar modo avión, cerrar la app desde multitarea y reabrir | La app abre sin red. Registrar dispositivo, versión y tiempo de cada lectura: todos los documentos completos en `< 300 ms` cada uno desde su selección y `100%` de hashes válidos | Obligatorio antes de la exposición |

---

## 3. Regla de Decisión Agregada de los 8 Filtros de Promoción (`Champion–Challenger`)

Aplicar el primer filtro que corresponda. Las diferencias se expresan en **puntos porcentuales** (1 representa un punto); tasas, AUC y valores p en `[0,1]`. Evaluar sin redondear. Los valores ausentes o no finitos no acreditan un filtro. El lote vacío con integridad válida y sin anomalías observables espera más muestras.

| Prioridad | Filtro evaluado | Condición de rechazo/bloqueo | Veredicto devuelto |
|---:|---|---|---|
| 1 | Integridad de artefactos, compatibilidad, esquema y CI (incluye lectura offline) | Evidencia inválida o incompleta, fallo de CI o integridad inferior al 100% | **`BLOCK`** |
| 2 | Cuarentena, incluidos duplicados detectados antes de deduplicar | Fracción de entradas contaminadas sobre el total recibido `> 0.25` (contar cada entrada una vez), `ROC-AUC < 0.98`, recall de ataques `< 0.95` o falsos positivos humanos `> 0.02` | **`REJECT`** |
| 3 | Tamaño muestral de decisiones nuevas válidas | `N < 500` | **`WAIT`** |
| 4 | Regresión por segmento (peor de 4 cuartiles temporales) | `worst_quartile_delta < -2.0 pp` | **`REJECT`** |
| 5 | Desperdicio de almacenamiento offline | `bytes_waste_delta > +1.0 pp` | **`REJECT`** |
| 6 | Regresión global de acierto Top-5 | `delta_top5 < 0` | **`REJECT`** |
| 7 | Evidencia estadística mínima y mejora práctica | `delta_top5 < +1.0 pp` **o** `bootstrap_ci95_lo <= 0` **o** `mcnemar_p >= 0.05` | **`WAIT`** |
| 8 | Todos los filtros 1–7 aprobados | Cumplimiento simultáneo al 100% | **`PROPOSE_PILOT`** (→ **`PROMOTE`** tras piloto sano) |

Evaluar `N` después de filtrar consentimiento, entorno, reintentos y cuarentena. La unidad es la primera petición elegible por decisión, no el número de eventos. Usar los mismos casos para ambos modelos, bootstrap pareado de 2,000 remuestreos y McNemar binomial bilateral exacto. El caso histórico de ganancia inferior a un punto debe conservar `WAIT` si pasa los filtros anteriores.
