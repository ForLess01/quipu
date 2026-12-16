# 11 — Definición del Producto Esperado (PRD — Quipu v1.0)

> **Visión de producto.** **`Quipu`** (*Predictive Offline Knowledge Engine*) es una PWA de investigación académica offline-first. Un estudiante puede buscar en su biblioteca sin enviar texto libre o elegir un tema curado para obtener un **paquete de estudio comprimido, verificado por SHA-256 y legible sin conexión**. Los modelos optimizan el paquete; su evidencia se consulta bajo demanda en `AI Inspector`, y su operación se controla en `/admin`.

---

## 1. Qué diferencia a un producto profesional de un MVP básico

| Dimensión | Proyecto estudiantil básico | **Producto esperado: Quipu v1.0** |
|---|---|---|
| **Interfaz e identidad** | Plantilla genérica con tablas crudas y botones sin estado | PWA instalable **100% en inglés**, identidad visual propia (`Quipu` Propuesta 10), tipografía editorial de lectura, responsive real (`375 px`–`1800 px`), modo oscuro/claro y los 6 estados UX completos |
| **Descubrimiento académico** | Lista fija o coincidencia exacta por título | Búsqueda libre sobre la biblioteca local; búsqueda federada bilingüe por tema curado con ranking **BM25 + TF-IDF + SVD** validado en **BEIR/SciFact**; y **`Guided Route` (`Start → Goal`)** sobre Wikispeedia/Clickstream |
| **Transparencia del ML** | Resultados sin explicación | Resumen comprensible para el estudiante; mapa SVD, tópicos NMF, árbol Ward y comparador **Q-Learning vs Greedy Top-N** disponibles solo al activar `AI Inspector` |
| **Experiencia offline real** | Solo funciona si no recargas la pestaña | Descarga atómica a **IndexedDB** + precaché de App Shell (Service Worker), verificación **SHA-256** por archivo, **estudio de lectura** con notas locales y ajuste tipográfico, enlaces rotulados `Saved Offline` vs `Requires Internet` y cola `Pending` persistente tras cerrar la app en modo avión |
| **Operación MLOps (`/admin`)** | Script `train.py` manual en laptop | Consola TI real con telemetría opt-in idempotente (`UNIQUE(event_id)`), **Isolation Forest Quarantine Gate**, **Champion–Challenger** (Bootstrap 95% CI + McNemar $p$-value + cuartiles), **Model Registry inmutable**, **Rollback 1-clic auditado** y **4 pipelines GitHub Actions** (CI con Playwright offline, CD, CT, Monitoring) |

---

## 2. Arquitectura funcional de los 5 módulos del producto

### Módulo 1 — `Explore` (descubrimiento académico bilingüe)
- **`Search Local Library`:** procesa y ordena texto libre solo en el dispositivo, contra documentos guardados en la biblioteca, tanto online como offline. No lo convierte en temas automáticamente ni lo transmite, tampoco como identificador, log, dato de telemetría o clave de caché. `Study Notes` nunca se envía al servidor.
- **`Search by Topic`:** tocar explícitamente uno de los cinco temas inicia la búsqueda federada. El tema viaja como `topic_id` de catálogo, nunca como texto escrito; el servidor resuelve las consultas curadas. Consulta Wikipedia, Wikibooks, arXiv (HTML comprimido), ALICIA–CONCYTEC, LA Referencia, DOAJ y CrossRef según los filtros. De **ALICIA** se guarda y muestra solo el resumen, con atribución y enlace a la ficha original; no se descarga la tesis completa.

| Tema en la interfaz | `topic_id` |
|---|---|
| `Automation in Peru` | `automation_peru` |
| `Lake Titicaca Water Quality` | `lake_titicaca_water` |
| `Quinoa Frost in the Altiplano` | `quinoa_frost_altiplano` |
| `Solar Energy in the Andes` | `solar_andes` |
| `Offline Learning in Rural Schools` | `offline_ml_education` |

- **Controles de presupuesto y contexto:**
  - `Storage Budget` (`50 KB` / `250 KB` / `1 MB` / `5 MB`)
  - `Study Time` (`15` / `30` / `45 min`)
  - `Languages` (`EN + ES` por defecto, `EN only`, `ES only`)
  - `Sources` (selección por fuente; no incluye la carga de archivos).
- **`Guided Route`:** conserva la selección separada de puntos del catálogo `Start → Goal` (p. ej., `Peru → Lake Titicaca`), sin reutilizar ni enviar texto libre de la biblioteca.
- **`Add Course PDF`:** el editor elige un PDF propio (≤ 10 MB) y ejecuta `Confirm Upload` en un flujo separado. Solo esa acción autoriza enviar el archivo; no se adjunta a búsquedas ni se envía al reconectar. El material incorporado se puede añadir a un paquete. Se conserva el flujo editorial Git sobre `data/curated/`.
- **Conectividad y origen:** cada conector tiene un timeout de **5 s**. Si falla una fuente o el servicio no responde, el cliente muestra una respuesta degradada en **<6 s** desde la selección del tema: resultados vivos disponibles, instantánea etiquetada o acceso a la biblioteca local si no hay respaldo. Usar `Online · Live Sources`, `Online · Partial Results`, `Cached Snapshot Fallback` u `Offline · Local Library` según lo observado. El plazo es un objetivo de la experiencia degradada, no una garantía de disponibilidad de infraestructura ni de resultados vivos.

### Módulo 2 — `Pack Planner` (planificador del paquete)
- **Estudiante por defecto:** resumen sin jerga (documentos, subtemas, fuentes, minutos y tamaño real), barra de presupuesto y espacio disponible. `Bundle List` muestra motivo en lenguaje simple, fuente, idioma (`EN`/`ES`), tamaño y acciones `Pin as Essential` / `Exclude`; recalculan el presupuesto sin alterar las métricas del modelo.
- **`AI Inspector` (`OFF` por defecto):** al activarlo se abre el comparador `Q-Learning vs Greedy Top-N` (utilidad, cobertura, diversidad, bytes usados y diferencia en bytes), el mapa SVD 2D con clusters K-Means y marcas de selección, y `Topics & Hierarchy` (NMF y Ward). No hay comparador, métricas de modelos ni gráficas científicas en la vista inicial.
- **Camino principal, ≤3 toques desde `Explore` con valores por defecto:** (1) elegir un tema y revisar el paquete que aparece sin un toque extra, (2) pulsar `Download Offline Pack` y esperar la verificación SHA-256 por archivo, (3) pulsar `Open Reader` al aparecer `Ready Offline`. Ni ajustar filtros ni activar el inspector es obligatorio.

### Módulo 3 — `Library & Offline Reading Studio`
- **Biblioteca offline (`Library`):** lista de paquetes guardados con estado (`Ready Offline`, `Preparing`, `Partial`), fecha, versión del modelo disponible en detalles, peso total, botón **`Verify Integrity`** (SHA-256) y eliminación con confirmación. Solo se confirma `Ready Offline` después de verificar todos los archivos localmente en IndexedDB y completar la descarga atómica.
- **Lector editorial (`Reader`):**
  - Lectura sin distracciones (`max-w-prose`), controles de fuente (`A- / A+`), tema (`Light / Sepia / Dark`) y atribución obligatoria (licencia CC BY-SA, arXiv o enlace al registro ALICIA cuando corresponda).
  - **Navegación consciente de conectividad:** cada enlace interno muestra explícitamente `Saved` (abre al instante offline) o `Requires Internet` (abre modal de confirmación con botón **`Save to Pending Queue`** y registra intento fallido si el usuario consintió telemetría).
  - **Panel de apuntes locales (`Study Notes`):** editor rápido guardado 100% en IndexedDB con exportación a `.md` (nunca sale del dispositivo).

### Módulo 4 — `Pending Queue & Privacy Settings`
- **Cola `Pending`:** lista deduplicada de documentos y temas curados elegidos explícitamente durante la desconexión, con peso estimado. No admite consultas de texto libre ni apuntes. Al recuperar red se habilitan `Download Now` y `Download All Now`; la descarga es independiente de la cola y sincronización de telemetría.
- **Ajustes (`Settings`):**
  - Medidor visual de almacenamiento del dispositivo + botón `Request Persistent Storage`.
  - **Privacidad estricta:** interruptor `Share anonymized telemetry to improve Quipu` **apagado por defecto** (`OFF`). Al apagarlo se purga inmediatamente la cola local de eventos pendientes.
  - Botón `Sync Telemetry Now` (solo visible si está activado, con lote enviado y respuesta idempotente). Ni el consentimiento ni la sincronización permiten enviar texto libre, notas, GPS o IP en los datos de aplicación.
  - Tarjeta de versiones locales: `App Version`, `Active Local Model`, `Fallback Model` y `Catalog Version`.

### Módulo 5 — `Admin MLOps Console` (`/admin`, protegida por `X-Admin-Key`)
- **Cabecera de entorno:** etiqueta fija (`Demo` / `Pilot` / `Production`), versión Champion activa, versión previa recuperable y estado de última sincronización.
- **Pestaña 1 — `Telemetry & Quarantine`:** contadores reales (`Received`, `Accepted`, `Duplicates Blocked`, `Rule Excluded`, `Isolation Forest Quarantined`), gráfica de distribución de scores de Isolation Forest y tabla agregada de causas de exclusión.
- **Pestaña 2 — `Champion vs Challenger`:** Forest Plot de **IC 95% Bootstrap Pareado (2,000)** + prueba de **McNemar ($p$-value)** + tabla por cuartiles temporales + veredicto automático (`BLOCK`, `WAIT`, `REJECT`, `PROPOSE_PILOT`) con explicación textual clara.
- **Pestaña 3 — `Model Registry & Rollback`:** tabla inmutable de releases (`v1.0.0`, candidatos, rechazados), hiperparámetros (curva K-Means Silhouette/DB + métricas BEIR/SciFact), SHA-256 de artefactos y botón **`Rollback to Stable`** con motivo obligatorio guardado en `admin_audit_log`.
- **Pestaña 4 — `Pipelines & Live Chaos Tests`:** estado de los 4 workflows de GitHub Actions y controles de laboratorio controlado (en entorno `demo`): **`Run CT with Clean Batch`** y **`Run CT with 20x Poisoned Batch`** para demostrar en vivo cómo el sistema bloquea la contaminación.

---

## 3. Criterios objetivos de aceptación del producto (Definition of Done)

1. **Reapertura en frío sin red:** Descargar un paquete y esperar `Ready Offline`. Cortar la red, cerrar por completo la app o el navegador y reabrir con el mismo almacenamiento persistente, aún sin red. En teléfono real y en una prueba automatizada que cierre y relance el navegador con el mismo perfil, abrir **todos** los documentos del paquete, incluidos los esenciales y los no abiertos antes. Medir cada lectura desde la selección del documento hasta que el contenido guardado es legible: objetivo **<300 ms por documento**, no un promedio. Verificar persistencia de apuntes y `Pending` para un enlace ausente. Una recarga de pestaña es una prueba aparte y no sustituye el cierre y relanzamiento.
2. **Prueba de integridad:** Alterar deliberadamente un byte en IndexedDB hace que `Verify Integrity` detecte el fallo de hash SHA-256 sin mostrar contenido corrupto como válido.
3. **Prueba de UX:** UI 100% en inglés, contenido académico marcado `EN` / `ES`, seis estados por pantalla (`Empty`, `Loading`, `Loaded`, `Error / Partial`, `Offline`, `Long Content`), WCAG AA y objetivos táctiles ≥48×48 px separados por ≥8 px. En 375 px y 1280 px, verificar el flujo de tres toques y que la vista inicial no muestre gráficas científicas ni el comparador.
4. **Prueba de rigor ML:** `pytest` verifica `NDCG@5 >= 0.55` en BEIR/SciFact, `ROC-AUC >= 0.98` en Isolation Forest Quarantine Gate, cobertura temática de Q-Learning `>= Greedy` en benchmarks controlados y rechazo determinístico del lote 20× duplicado.
5. **Evidencia de despliegue y CI/CD/CT:** Verificar una URL HTTPS pública y un QR funcional cuando se despliegue, y registrar ejecuciones observadas de GitHub Actions. Vercel, Azure Container Apps y Supabase `sa-east-1` son infraestructura prevista, no una promesa de disponibilidad.
6. **Prueba de privacidad y degradación:** Inspeccionar tráfico con telemetría apagada y activada: escribir y buscar texto libre y guardar notas no transmite esos datos; tocar un tema envía su `topic_id`; la selección de un PDF no lo envía hasta `Confirm Upload`. Simular timeout de un conector a los 5 s y caída total del servicio: mostrar el modo degradado en <6 s sin ocultar resultados útiles ni confundir un resumen ALICIA con texto completo. Verificar que desactivar telemetría purga solo su cola y conserva `Pending`.

**Referencias:** [Guía responsive y gráficas](09_DESARROLLO_WEB_MOVIL_RESPONSIVE_Y_GRAFICAS.md) · [Journeys y wireframes](13_ARQUITECTURA_UI_UX.md).
