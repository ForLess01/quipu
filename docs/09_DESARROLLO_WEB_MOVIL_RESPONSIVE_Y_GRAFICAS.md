# 09 — Guía de Desarrollo Web, Móvil, Responsive, UX y Gráficas Científicas

> **Propósito:** Hacer que Quipu funcione como biblioteca de estudio sin conexión en móvil (375 px) y escritorio (1280 px+). La interfaz es 100% en inglés. El estudiante ve un resumen simple del paquete; las gráficas científicas quedan en `AI Inspector` (`OFF` por defecto) o en `/admin`.

---

## 1. Arquitectura Web & Móvil Responsive (Mobile-First PWA)

### 1.1 Breakpoints y estructura de navegación
| Viewport | Dispositivo objetivo | Layout y Navegación | Regla crítica |
|---|---|---|---|
| **375–430 px** | iPhone SE / iPhone 15 / Android móvil | Barra inferior fija: `Explore`, `Library`, `Pending`, `Settings`. La consola tiene ruta dedicada `/admin` y no es un destino de la barra estudiantil. | Usar `100dvh` y `padding-bottom: env(safe-area-inset-bottom)` |
| **768–1023 px** | Tablet vertical/horizontal | Navegación lateral colapsable + grid de 2 columnas en tarjetas y planificador | El layout se adapta (no solo se encoge) |
| **1024–1440 px** | Laptop / proyector de sustentación | Barra lateral fija (240 px) + área principal con `max-w-6xl`. Panel científico lado a lado solo con `AI Inspector` activo. | En `1280×720` o `1366×768`, evitar scroll horizontal en el planificador y sus gráficas |
| **1800 px+** | Monitor ultrawide | Contenedor centrado `max-w-7xl mx-auto` | Evitar líneas de lectura de >75 caracteres (`max-w-prose` en el Lector) |

### 1.2 Ergonomía táctil y accesibilidad (WCAG AA + Apple HIG)
- **Objetivos táctiles:** todos los botones, chips de presupuesto y enlaces interactivos en móvil deben medir **≥ 48×48 px** con **≥ 8 px** de separación entre sí.
- **Protección de hover en móvil:** encapsular efectos hover dentro de `@media (hover: hover) and (pointer: fine)` para evitar estados pegados al tocar en pantalla táctil.
- **Contraste y semántica:** contraste mínimo **4.5:1** en texto normal y **3:1** en componentes UI; **nunca indicar estados solo por color** (siempre acompañar con texto e icono: `Ready Offline`, `Requires Internet`, `Quarantined`, `Rejected`).
- **Teclado y lectores de pantalla:** navegación completa por `Tab`, anillos de foco visibles (`focus-visible:ring-2`), retorno de foco al disparador al cerrar modales/drawers y `aria-live="polite"` para avisos de cambio online/offline.

---

## 2. Inventario Obligatorio de Estados UX (`ux-baseline-check`)

Cada pantalla debe cubrir los seis estados con controles coherentes con lo disponible:

| Pantalla | Empty | Loading | Loaded | Error / Partial | Offline | Long Content |
|---|---|---|---|---|---|---|
| **Explore** | `Search Local Library` y cinco temas en `Search by Topic` | Tarjetas provisionales y progreso de fuentes al buscar por tema | Resultados con idioma, fuente y origen visibles | Conservar resultados parciales; marcar `Cached Snapshot Fallback` o mostrar acceso a `Library` | Búsqueda local activa; búsqueda federada y carga PDF no disponibles, con motivo visible | Títulos a dos líneas con acceso al texto completo por teclado o toque |
| **Pack Planner** | Guía para elegir tema o ajustar presupuesto | Progreso `Preparing your pack`, sin jerga | Resumen humano y `Download Offline Pack`; `Open Reader` tras `Ready Offline` | Explicar si los esenciales no caben o si falló la verificación; no mostrar `Ready Offline` | Último plan guardado; descarga desde la red deshabilitada con motivo visible | Lista con barra fija de tamaño, p. ej. `52.8 KB / 60 KB` |
| **Library** | `No offline packs yet` con acceso a `Explore` | Progreso real por archivo y verificación SHA-256 | Paquetes verificados y acceso al lector | Explicar falta de espacio y ofrecer liberar almacenamiento; distinguir `Partial` de `Ready Offline` | Buscar en lo guardado sin red | Lista por paquetes con nombres completos accesibles |
| **Reader** | `No reading selected`, con regreso a `Library` | Estado breve `Opening reading` | Contenido guardado legible, fuente, idioma y `Study Notes` | Aviso si falta contenido o no pasa verificación; no mostrarlo como válido | Lectura y notas locales; `Saved` abre sin red y `Requires Internet` permite guardar en `Pending` | Índice, controles `A- / A+` y `max-w-prose` |
| **Pending** | `No missed readings queued` | Progreso individual visible | Elementos deduplicados y `Download Now` / `Download All Now` disponibles con red | Conservar el pendiente y aplicar backoff si se corta el reintento | Mostrar `Waiting for connection` con descarga deshabilitada | Lista por documento o tema curado, sin duplicados |
| **Settings** | `No telemetry queued` o `Not available` para valores aún no medidos | Estado `Checking storage`, sin fingir valores | Almacenamiento, versiones y controles de privacidad | Explicar el fallo de una acción y conservar los demás ajustes | Almacenamiento, versiones locales y privacidad accesibles; no sincronizar telemetría | Agrupar por `Storage`, `Privacy` y `Versions` |
| **Admin MLOps** | `No live production activity yet`, sin falsos ceros | Esqueleto de métricas y tablas | Entorno, datos y controles según acceso | Error de autenticación 401 o datos parciales identificados | Última instantánea, si existe, marcada `Stale / Read-only`; sin mutaciones | Paginación y scroll horizontal contenido en tablas |

### Límites de privacidad y red

- `Search Local Library` procesa y rankea texto libre solo sobre la biblioteca en IndexedDB, con o sin conexión. No se envía texto libre ni `Study Notes`, ni se codifican en IDs, logs, telemetría o claves de caché.
- Solo al elegir un tema explícitamente se inicia la búsqueda federada por `topic_id`: `automation_peru`, `lake_titicaca_water`, `quinoa_frost_altiplano`, `solar_andes` u `offline_ml_education`. Respetar límites por fuente y TTL de 30 min. Con timeout de **5 s** por conector, mostrar respuesta degradada en **<6 s** desde la selección: fuentes que respondieron, instantánea identificada o biblioteca local. Ni el backend ni las fuentes externas tienen disponibilidad garantizada.
- `Add Course PDF` (≤ 10 MB) requiere `Confirm Upload`; no se adjunta a la búsqueda ni se envía al reconectar. De ALICIA se guarda solo el resumen con atribución y enlace al registro. `Pending` (documentos o temas curados elegidos) y la cola de telemetría son independientes; la telemetría está `OFF` por defecto.

### Criterio de lectura offline

Desde `Explore`, el flujo usual es elegir tema → revisar el paquete sin toque adicional → pulsar `Download Offline Pack` → pulsar `Open Reader`. Mostrar `Ready Offline` solo después de la descarga atómica y de verificar todos los archivos por SHA-256 en IndexedDB. Para validar la **reapertura en frío**, cortar la red, cerrar por completo la app o el navegador y relanzar con el mismo almacenamiento persistente, sin red. Abrir **todos los documentos del paquete, incluidos los esenciales**, y medir cada apertura desde la selección hasta contenido legible: **<300 ms por documento**. Una recarga de pestaña no cubre ese escenario. Ver el [PRD](11_PRODUCTO_ESPERADO_PRD.md) y los [journeys y wireframes](13_ARQUITECTURA_UI_UX.md).

---

## 3. Micro-interacciones y Movimiento (`emil-design-eng`)

- **Presupuesto de duración:** feedback de botón `100–160 ms`, popovers `125–200 ms`, drawers/modales `200–280 ms` (nunca >300 ms en UI productiva).
- **Curvas:** usar `--ease-out: cubic-bezier(0.23, 1, 0.32, 1)` para entradas/salidas; nunca `ease-in` ni `transition: all`.
- **Feedback táctil:** `.btn:active { transform: scale(0.97); }` y entradas desde `scale(0.95) + opacity: 0` (nunca desde `scale(0)`).
- **Regla de teclado y accesibilidad:** cero animaciones en atajos de teclado; respetar `@media (prefers-reduced-motion: reduce)` dejando solo fundidos suaves de opacidad.
- **Rendimiento GPU:** animar exclusivamente `transform` y `opacity` (evita recalcular layout en teléfonos modestos).

---

## 4. Sistema de Gráficas Científicas y ML (Qué Graficar y Con Qué Librería)

### 4.1 Selección de librería de gráficas (decisión basada en peso PWA)
| Librería | Peso aprox. (gzip) | Ventajas | Desventajas | Veredicto |
|---|---:|---|---|---|
| **Recharts** (React + D3 modular) | **~45–65 KB** | Declarativa en React, responsive (`ResponsiveContainer`), tooltips accesibles, ligera para precaché PWA | Menos apta para 3D o >50k puntos crudos | **ELEGIDA para casi todas las gráficas** |
| **SVG propio en React** | **0 KB extra** | Control total para dendrogramas jerárquicos, gauges de almacenamiento y líneas de versión | Requiere escribir el componente | **ELEGIDA para árbol jerárquico, gauge de MB y timeline de releases** |
| Plotly.js | ~1,000+ KB (3.5 MB sin comprimir) | Muy potente científicamente | Pesadísima para PWA móvil offline; penaliza LCP y caché inicial | **DESCARTADA** |

### 4.2 Mapa exacto de las 8 gráficas del sistema

#### A. Solo con `AI Inspector` activo en `Pack Planner`
1. **Knowledge Map (SVD 2D):** cada punto representa un documento en las dos primeras dimensiones de TruncatedSVD. El color indica el grupo de K-Means y la forma distingue documentos seleccionados (★) de los demás (●). Al activar un punto se muestran título, fuente y tamaño en KB. Si faltan dimensiones, mostrar la lista agrupada sin inventar coordenadas.
2. **NMF Topic Composition (Stacked Horizontal Bar — Recharts):** muestra los tópicos latentes descubiertos por NMF y qué proporción del paquete cubre cada subtema.
3. **Hierarchical Subtopic Tree (Tree/Dendrogram — SVG ligero):** organiza visualmente los subtemas encontrados por Clustering Jerárquico (Ward) para explorar el paquete como un mapa conceptual.
4. **Q-Learning vs Greedy Top-N Comparison (Grouped Bar — Recharts):** compara *Total Utility*, *Topic Coverage (%)*, *Source Diversity (%)* y *Bytes Used*, con la diferencia de bytes entre paquetes. Muestra los valores observados, incluidos empates o retrocesos; no aparece ningún banner ni vista previa del comparador con el inspector apagado.

#### B. En la vista del estudiante (indicador operativo, no científico)
5. **Storage & Study Budget Gauge (Progress Ring / Bar — SVG):** muestra `Used KB / Budget KB` y la estimación de espacio disponible (`navigator.storage.estimate()`).

#### C. Solo en la consola MLOps (`/admin`, protegida por `X-Admin-Key`)
6. **Champion vs Challenger 95% Bootstrap CI Forest Plot (Error Bar Chart — Recharts/SVG):** grafica $\Delta$ Top-5 (pp) con barras de error `[ci_lo, ci_hi]` y referencias en `0` y `+1.0 pp`. Explica el resultado observado de cada lote; no sustituye las demás compuertas ni presupone un veredicto.
7. **Isolation Forest Telemetry Quarantine Chart (Histograma + Línea de Umbral — Recharts):** distribución de *anomaly scores* separando sesiones estudiantiles limpias de sesiones tóxicas/duplicadas bloqueadas en cuarentena.
8. **K-Means Hyperparameter Curve (Dual-Axis Line: Silhouette ↑ & Davies-Bouldin ↓ — Recharts):** evidencia visual de optimización de hiperparámetros (codo en `k=20`).

### 4.3 Paleta daltónica-segura (Okabe-Ito adaptada)
Usar una paleta profesional de alto contraste (tema editorial técnico claro por defecto, con modo oscuro opcional para lectura nocturna en viaje):
- **Primario / RL seleccionado:** `#0F4C81` (azul zafiro profundo)
- **Éxito / Ready Offline:** `#0F766E` (verde azulado)
- **Alerta / Waiting / Pending:** `#B45309` (ámbar oscuro, contraste >4.5:1)
- **Peligro / Rejected / Quarantined:** `#B91C1C` (rojo carmesí)
- **Clusters K-Means (5 colores distinguibles):** `#0F4C81`, `#0F766E`, `#D97706`, `#7C3AED`, `#DB2777` (siempre acompañados de etiqueta textual de tópico).
