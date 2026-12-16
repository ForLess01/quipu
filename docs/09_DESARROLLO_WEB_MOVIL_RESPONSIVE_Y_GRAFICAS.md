# 09 — Guía de Desarrollo Web, Móvil, Responsive, UX y Gráficas Científicas

> **Propósito:** Definir estándares concretos de ingeniería frontend para que OFFGRID se sienta como una **aplicación académica profesional de nivel producto**, fluida en el celular de la docente (375 px) y clara en pantalla de escritorio (1280 px+), 100% **en inglés**, accesible y con gráficas útiles que no pesen megabytes offline.

---

## 1. Arquitectura Web & Móvil Responsive (Mobile-First PWA)

### 1.1 Breakpoints y estructura de navegación
| Viewport | Dispositivo objetivo | Layout y Navegación | Regla crítica |
|---|---|---|---|
| **375–430 px** | iPhone SE / iPhone 15 / Android móvil | **Bottom Tab Bar fija** (4 pestañas: `Explore`, `Library`, `Pending`, `Settings` + acceso `Admin` en menú) | Usar `100dvh` (nunca `100vh` por el salto de barra en iOS Safari) y `padding-bottom: env(safe-area-inset-bottom)` |
| **768–1023 px** | Tablet vertical/horizontal | Navegación lateral colapsable + grid de 2 columnas en tarjetas y planificador | El layout se adapta (no solo se encoge) |
| **1024–1440 px** | Laptop / proyector de sustentación | **Sidebar fija izquierda (240 px)** + área principal con `max-w-6xl` + panel comparador lado a lado | Proyector típico de aula es `1280×720` o `1366×768`: asegurar que las gráficas y KPIs entren sin scroll horizontal |
| **1800 px+** | Monitor ultrawide | Contenedor centrado `max-w-7xl mx-auto` | Evitar líneas de lectura de >75 caracteres (`max-w-prose` en el Lector) |

### 1.2 Ergonomía táctil y accesibilidad (WCAG AA + Apple HIG)
- **Objetivos táctiles:** todos los botones, chips de presupuesto y enlaces interactivos en móvil deben medir **≥ 48×48 px** con **≥ 8 px** de separación entre sí.
- **Protección de hover en móvil:** encapsular efectos hover dentro de `@media (hover: hover) and (pointer: fine)` para evitar estados pegados al tocar en pantalla táctil.
- **Contraste y semántica:** contraste mínimo **4.5:1** en texto normal y **3:1** en componentes UI; **nunca indicar estados solo por color** (siempre acompañar con texto e icono: `Ready Offline`, `Requires Internet`, `Quarantined`, `Rejected`).
- **Teclado y lectores de pantalla:** navegación completa por `Tab`, anillos de foco visibles (`focus-visible:ring-2`), retorno de foco al disparador al cerrar modales/drawers y `aria-live="polite"` para avisos de cambio online/offline.

---

## 2. Inventario Obligatorio de Estados UX (`ux-baseline-check`)

Ninguna pantalla se considera terminada si falta alguno de estos estados:

| Pantalla | Empty | Loading | Error / Partial | Offline | Long Content |
|---|---|---|---|---|---|
| **Explore** | Chips de 5 consultas sugeridas (UNA Puno + Ingeniería) + CTA inmediato | Skeleton de tarjetas + barra de fuentes consultadas | Banner parcial si falla 1 conector (muestra los que sí respondieron + etiqueta `Cached Fallback`) | Cambia automáticamente a **Local Offline Search** sobre IndexedDB con aviso claro | Truncado de títulos a 2 líneas (`line-clamp-2`) con tooltip |
| **Pack Planner** | Guía para elegir tema/presupuesto | Indicador de optimización Q-Learning (<300 ms) | Aviso si `budget < essential_bytes` (impide descarga incompleta) | Muestra último plan guardado, deshabilita `Download New` con razón explícita | Lista scrolleable con barra fija inferior de tamaño `52.8 KB / 60 KB` |
| **Library & Reader** | *"No offline packs yet — Build your first pack"* | Progreso real por archivo + verificación `SHA-256` | Captura explícita de `QuotaExceededError` con botón para liberar espacio | **100% operativo:** lectura completa, apuntes locales y enlaces `Saved` vs `Requires Internet` | Índice flotante + controles de tamaño de fuente (`A- / A+`) + `max-w-prose` |
| **Pending** | *"No missed readings queued"* | Estado de descarga individual | Reintento con backoff si vuelve a caer la red | Muestra ítems encolados con `Download Now` deshabilitado (`Waiting for connection`) | Deduplicación visual por documento |
| **Admin MLOps** | *"No live production activity yet"* (sin falsos ceros) | Skeleton de métricas y tablas | Error de autenticación 401 claro sin romper la página | Vista de última instantánea cacheada marcada como `Stale / Read-only` | Paginación / tablas con scroll horizontal contenido |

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

#### A. En la experiencia del Estudiante (`Explore` y `Pack Planner`)
1. **PCA 2D Knowledge Map (Scatter Plot — Recharts):** cada punto es un documento real coloreado por su cluster **K-Means**, con forma distinta para documentos seleccionados por **Q-Learning** (★) vs no seleccionados (●). Al tocar/clicar un punto muestra título, fuente (`ALICIA`, `arXiv`, `Wiki`, `DOAJ`) y tamaño en KB.
2. **NMF Topic Composition (Stacked Horizontal Bar — Recharts):** muestra los tópicos latentes descubiertos por NMF y qué proporción del paquete cubre cada subtema.
3. **Hierarchical Subtopic Tree (Tree/Dendrogram — SVG ligero):** organiza visualmente los subtemas encontrados por Clustering Jerárquico (Ward) para explorar el paquete como un mapa conceptual.
4. **Q-Learning vs Greedy Top-N Comparison (Grouped Bar — Recharts):** compara lado a lado *Total Utility*, *Topic Coverage (%)*, *Source Diversity (%)* y *Bytes Used* — prueba visual inmediata de la superioridad del RL frente a un ranking tipo Google.
5. **Storage & Study Budget Gauge (Progress Ring / Bar — SVG):** muestra `Used KB / Budget KB` y espacio libre real del teléfono (`navigator.storage.estimate()`).

#### B. En la Consola MLOps del Administrador (`/admin`)
6. **Champion vs Challenger 95% Bootstrap CI Forest Plot (Error Bar Chart — Recharts/SVG):** grafica $\Delta$ Top-5 (pp) con sus barras de error `[ci_lo, ci_hi]` y línea vertical de umbral en `0` y `+1.0 pp` — deja visualmente indiscutible por qué `+1,000` espera, `+7,535` mejora y `20× duplicado` se rechaza.
7. **Isolation Forest Telemetry Quarantine Chart (Histograma + Línea de Umbral — Recharts):** distribución de *anomaly scores* separando sesiones estudiantiles limpias de sesiones tóxicas/duplicadas bloqueadas en cuarentena.
8. **K-Means Hyperparameter Curve (Dual-Axis Line: Silhouette ↑ & Davies-Bouldin ↓ — Recharts):** evidencia visual de optimización de hiperparámetros (codo en `k=20`).

### 4.3 Paleta daltónica-segura (Okabe-Ito adaptada)
Usar una paleta profesional de alto contraste (tema editorial técnico claro por defecto, con modo oscuro opcional para lectura nocturna en viaje):
- **Primario / RL seleccionado:** `#0F4C81` (azul zafiro profundo)
- **Éxito / Offline Ready:** `#0F766E` (verde azulado)
- **Alerta / Waiting / Pending:** `#B45309` (ámbar oscuro, contraste >4.5:1)
- **Peligro / Rejected / Quarantined:** `#B91C1C` (rojo carmesí)
- **Clusters K-Means (5 colores distinguibles):** `#0F4C81`, `#0F766E`, `#D97706`, `#7C3AED`, `#DB2777` (siempre acompañados de etiqueta textual de tópico).
