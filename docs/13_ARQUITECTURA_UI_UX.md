# 13 — Arquitectura de UI y Experiencia de Usuario por Rol (UX — Quipu v1.0)

> **Principio rector:** un estudiante debe poder elegir un tema, descargar su paquete y empezar a leer en **≤3 toques**, sin jerga técnica. `AI Inspector` (`OFF` por defecto) concentra las gráficas científicas de evaluación; `/admin` aísla las operativas. La búsqueda privada de la biblioteca funciona incluso sin señal. Toda la interfaz está en inglés; el contenido académico se etiqueta `EN` o `ES`.

---

## 0. Matriz de Experiencia por Tipo de Usuario (Qué ve y qué NO ve cada rol)

| Perfil de usuario | Objetivo real | Qué ve en pantalla | Qué permanece oculto / diferido | Acceso / Navegación |
|---|---|---|---|---|
| **1. Student** *(modo por defecto)* | Buscar un tema, descargar un paquete liviano en **≤ 3 toques** y leer + tomar apuntes sin Internet | Buscador limpio, presupuesto simple (`Quick 15m` / `Deep 45m` / `MB`), lista agrupada por **subtemas legibles** (*"Balanced across 5 subtopics · 4 sources · 62 KB"*), botón directo **`Download Offline Pack`**, Lector editorial con apuntes locales, enlaces `Saved` / `Requires Internet` y cola `Pending` | Sin jerga ML, gráficas científicas ni pestañas `/admin` | Barra inferior móvil de 4 accesos (`Explore`, `Library`, `Pending`, `Settings`) o sidebar izquierda en escritorio |
| **2. Evaluator / Researcher** *(Docente / Jurado — modo `AI Inspector`)* | Evaluar cómo se compara el paquete con una selección convencional | Al activar `AI Inspector` en el `Pack Planner`: `Q-Learning vs Greedy Top-N`, `Knowledge Map (SVD 2D)`, tópicos NMF y árbol Ward. `Guided Route` sigue disponible como modo independiente. | Controles de producción (rollback / promoción) | Un toque en `AI Inspector` o `Why Quipu picked this pack`; sin comparador ni vistas previas con el modo apagado |
| **3. Academic Editor** *(Docente / Curador)* | Incorporar separatas del curso, sílabos o colecciones verificadas | `Add Course PDF` (≤ 10 MB) con `Confirm Upload` como acción separada de la búsqueda; Pull Requests sobre `data/curated/` validados por CI | No requiere panel CMS aparte ni acceso a actividad de alumnos | Acción separada en `Explore` + flujo Git |
| **4. IT / MLOps Admin** *(Operador TI)* | Vigilar salud del sistema, frenar lotes tóxicos, auditar Champion–Challenger y hacer rollback | Cabecera de entorno (`Demo` / `Pilot` / `Production`) + 4 pestañas: `Telemetry & Quarantine` (Isolation Forest), `Champion vs Challenger` (Bootstrap 95% + McNemar), `Model Registry & Rollback` (curva K-Means) y `Pipelines & Live Chaos Tests` | Apuntes privados y texto libre de búsquedas de estudiantes | Ruta dedicada `/admin`, por URL directa o `Settings → IT Console` para operadores, siempre protegida por `X-Admin-Key` |

---

## 1. Arquitectura de Información (Sitemap y Navegación)

```mermaid
flowchart TD
    ROOT["Quipu PWA Shell\nOnline / Offline"]
    ROOT --> EXP["/explore\nSearch by Topic & Guided Route"]
    EXP --> LOCAL["Search Local Library\nOn-device only"]
    EXP --> PDF["Add Course PDF\nConfirm Upload separately"]
    ROOT --> LIB["/library\nSaved Offline Packs & Local Search"]
    ROOT --> PEN["/pending\nMissed Offline Readings"]
    ROOT --> SET["/settings\nStorage · Privacy Opt-In · Versions"]
    ROOT -.->|Operator access only| ADM["/admin (X-Admin-Key)\nMLOps Control Plane"]

    EXP --> PLAN["/planner/:queryId\nStudy Pack"]
    PLAN -->|Opt in| INS["AI Inspector\nComparison, Map & Topics"]
    PLAN -->|Download Offline Pack| LIB
    PLAN -->|Open Reader after Ready Offline| READ
    LIB --> READ["/reader/:packId/:docId\nEditorial Reader + Local Notes\n+ Saved/Online Links"]
    READ -->|Click Missing Link Offline| PEN
    PEN -->|Reconnect -> Download Now| LIB
```

- **Navegación móvil (`< 768 px`):** barra inferior fija con cuatro destinos: `Explore`, `Library`, `Pending` (con contador) y `Settings`. Altura `64 px + env(safe-area-inset-bottom)` dentro de `100dvh`.
- **Navegación escritorio (`>= 1024 px`):** barra lateral fija (`240 px`) con logo `quipu-mark-light.svg` / `quipu-mark-dark.svg` y los mismos cuatro destinos. Ninguna de las dos barras incluye `/admin`.

---

## 2. Sistema de Design Tokens (Arquitectura de 3 Capas — Alineado a Quipu #10)

### Capa 1 — Primitivos (extraídos de la marca ganadora `Propuesta 10`)
```css
:root {
  --q-navy-950: #0B1220;   /* Fondo squircle oficial Quipu #10 */
  --q-sapphire-700: #0F4C81;
  --q-teal-600: #0F766E;
  --q-teal-400: #14B8A6;   /* Cuerda central Quipu #10 */
  --q-gold-600: #D97706;
  --q-gold-400: #F59E0B;   /* Cuerda derecha Quipu #10 */
  --q-slate-50: #F8FAFC;
  --q-slate-100: #F1F5F9;
  --q-slate-200: #E2E8F0;
  --q-slate-600: #475569;
  --q-slate-900: #0F172A;
  --q-red-700: #B91C1C;
}
```

### Capa 2 — Tokens Semánticos (Modo Claro Editorial por defecto + Modo Oscuro Nocturno)
| Token semántico | Modo Claro (`default`) | Modo Oscuro (`dark`) | Uso UX |
|---|---|---|---|
| `--surface-canvas` | `#F8FAFC` | `#0B1220` | Fondo principal de la app |
| `--surface-card` | `#FFFFFF` | `#111B2E` | Tarjetas de documentos, paneles y gráficas |
| `--border-subtle` | `#E2E8F0` | `#1E2D45` | Separadores limpios de 1 px |
| `--text-primary` | `#0F172A` | `#F8FAFC` | Títulos y lectura principal (contraste > 12:1) |
| `--text-muted` | `#475569` | `#94A3B8` | Metadatos, bytes, fechas (contraste > 4.6:1) |
| `--brand-primary` | `#0F4C81` | `#14B8A6` | Acciones primarias y selección RL |
| `--status-offline-ready` | `#0F766E` | `#14B8A6` | Insignia `Ready Offline` y SHA-256 verificado |
| `--status-pending` | `#B45309` | `#F59E0B` | Insignia `Requires Internet` / `Waiting` |
| `--status-danger` | `#B91C1C` | `#F87171` | `Rejected` / `Quarantined` / `QuotaExceeded` |

### Capa 3 — Tipografía y Escala Espacial
- **UI & Datos:** `Inter` (o sistema sans) con `font-variant-numeric: tabular-nums` obligatorio en tablas de métricas, bytes, porcentajes y timestamps.
- **Lector Editorial (`Reader`):** `Newsreader` / `Georgia` serif opcional (conmutador `Sans / Serif`), `line-height: 1.72`, `max-width: 68ch` (`max-w-prose`) para lectura prolongada sin fatiga en viaje.
- **Ritmo espacial:** base `4 px` (`8 / 12 / 16 / 24 / 32 px`), radios `12 px` en tarjetas, `9999 px` en insignias, objetivos táctiles ≥48×48 px separados por ≥8 px.
- **Accesibilidad:** WCAG AA, con foco visible, navegación por teclado y estado expresado con texto e icono, nunca solo con color. Aplicar los seis estados por pantalla de la [guía responsive y de gráficas](09_DESARROLLO_WEB_MOVIL_RESPONSIVE_Y_GRAFICAS.md): `Empty`, `Loading`, `Loaded`, `Error / Partial`, `Offline`, `Long Content`.

---

## 3. Los 4 Flujos Principales de Experiencia de Usuario (User Journeys)

### Journey A — Descubrimiento y Empaquetado Predictivo (Online)
1. **Toque 1 — Elegir tema:** desde `Explore`, tocar un tema de `Search by Topic` (p. ej., `Automation in Peru`). Cada conector tiene un timeout de 5 s. Si hay fallos, mostrar respuesta degradada en <6 s desde el toque, con `Online · Partial Results`, `Cached Snapshot Fallback` o acceso a `Library` si no hay resultados utilizables. `Online · Live Sources` identifica resultados vivos, no disponibilidad garantizada de la infraestructura.
2. **Revisar sin toque obligatorio:** si hay material utilizable, se abre el planificador con los valores iniciales y se muestra el número de lecturas, subtemas, fuentes, minutos y espacio. Ajustar filtros, fijar o excluir una lectura y activar `AI Inspector` son acciones opcionales. El comparador solo aparece dentro del inspector activo.
3. **Toque 2 — Guardar:** pulsar `Download Offline Pack`. La barra avanza archivo por archivo. El paquete se confirma de forma atómica después de que todos los archivos pasan SHA-256 en IndexedDB; recién entonces aparece `Ready Offline`.
4. **Toque 3 — Leer:** pulsar `Open Reader`.

**Entradas independientes en `Explore`:**
- `Search Local Library` procesa y rankea el texto libre en el dispositivo, contra lo guardado, online u offline. No envía texto o apuntes ni los usa como identificadores, logs, datos de telemetría o claves de caché.
- `Search by Topic` transmite un `topic_id` solo tras elegir el tema: `automation_peru`, `lake_titicaca_water`, `quinoa_frost_altiplano`, `solar_andes` u `offline_ml_education`. Para nombres de los temas y filtros, ver el [PRD](11_PRODUCTO_ESPERADO_PRD.md). `Guided Route` usa una selección independiente de `Start` y `Goal` del catálogo.
- `Add Course PDF` permite al editor elegir un archivo (≤ 10 MB) y enviarlo solo con `Confirm Upload`. No se adjunta a una búsqueda ni se envía al recuperar conexión.

### Journey B — Lectura Real en Modo Avión (Prueba Estrella de la Exposición)
1. Con un paquete en `Ready Offline` y un apunte guardado, apagar Wi-Fi y datos móviles, cerrar completamente la app y reabrirla desde el ícono de Quipu, aún sin red. Una recarga de pestaña no es una reapertura en frío; en la prueba automatizada se cierra el navegador y se relanza con el mismo perfil persistente sin red.
2. El App Shell se sirve desde caché y la cabecera anuncia `Offline · Local Library` (`aria-live="polite"`). `Search Local Library` sigue disponible.
3. Desde `Library`, abrir todos los documentos del paquete, incluidos los esenciales y los no leídos antes. Objetivo **<300 ms por documento** desde la selección hasta que el contenido guardado queda legible. Si el paquete incluye arXiv y ALICIA, abrir el texto guardado de arXiv y **solo el resumen** de ALICIA con su atribución y enlace al registro, nunca la tesis completa. Confirmar que `Study Notes` conserva el apunte.
4. Al tocar un enlace `Requires Internet`, el diálogo explica por qué no se puede abrir y ofrece `Save to Pending Queue` sin interrumpir la lectura.

### Journey C — Reconexión y Sincronización Responsable
1. Al volver Internet, la cabecera cambia a `Back Online`.
2. En `/pending`, se habilitan `Download Now` y `Download All Now` para documentos o temas curados guardados por el estudiante, sin texto libre ni notas. Esta cola no depende del consentimiento de telemetría.
3. En `/settings`, `Share anonymized telemetry to improve Quipu` está `OFF` por defecto. `Sync Telemetry Now` solo aparece tras el consentimiento; si se reenvía un lote, la UI muestra la respuesta idempotente. Apagar la opción purga su cola de eventos y conserva `Pending`.

### Journey D — Operación MLOps del Administrador TI (`/admin`)
1. El administrador ingresa su clave (`X-Admin-Key`) y observa la cabecera `Environment: Demo · Active: v1.0.0`.
2. Ejecuta **`Run CT — 20x Poisoned Batch`**: ve en vivo cómo **Isolation Forest** manda las sesiones tóxicas a cuarentena y cómo el Forest Plot de **Bootstrap 95% CI + McNemar** marca **`REJECTED`**, conservando `v1.0.0` intacto.
3. Prueba **`Rollback to Previous Stable`** con motivo obligatorio y verifica el registro inmutable en `Audit Log`.

---

## 4. Wireframes Estructurales (Móvil `375 px` vs Escritorio `1280 px`)

### 4.1 Pantalla `Explore` en móvil (`375 px`) — entradas separadas

```text
┌──────────────────────────────────┐
│ Explore                          │
│ Search Local Library             │
│ [ Search saved readings        ] │
│ Search by Topic                  │
│ [ Automation in Peru           ] │
│ [ Lake Titicaca Water Quality  ] │
│ [ Quinoa Frost in the Altiplano ] │
│ [ Solar Energy in the Andes    ] │
│ [ Offline Learning in Rural     │
│   Schools                      ] │
│ [ Guided Route                 ] │
│ [ Add Course PDF               ] │
├──────────────────────────────────┤
│ Explore  Library Pending Settings│
└──────────────────────────────────┘
```

El tema que ocupa dos líneas es un solo control táctil. `Add Course PDF` abre un flujo separado con `Choose PDF` y `Confirm Upload`. Sin red, el buscador local sigue activo; los temas pueden guardarse en `Pending` sin buscar en la red, y la carga de PDF muestra `Requires Internet`.

### 4.2 Pantalla `Pack Planner` en móvil (`375 px`) — estudiante e inspector
```text
  [A] STUDENT DEFAULT                     [B] AI INSPECTOR ON
┌─────────────────────────────┐         ┌─────────────────────────────┐
│ ← Study Pack  52.8 / 250 KB │         │ ← Study Pack  [AI Insp: ON] │
├─────────────────────────────┤         ├─────────────────────────────┤
│ Automation in Peru          │         │ Q-Learning vs Greedy Top-N  │
│ 8 readings · 5 subtopics    │         │ Topics: 5/5   Sources: 4/4  │
│ ~18 min read · 4 sources    │         ├─────────────────────────────┤
├─────────────────────────────┤         │ [Compare] [SVD 2D] [Topics] │
│ Subtopics covered:          │         │  ┌───────────────────────┐  │
│ [RPA][Peru Labor][Industry] │         │  │  Scatter SVD 2D /     │  │
│                             │         │  │  RL vs Greedy Chart   │  │
│ ┌─────────────────────────┐ │         │  └───────────────────────┘  │
│ │ RPA in Peru Banking [ES]│ │         │  NMF: automation, Peru...   │
│ │ ALICIA · Summary · 8 KB │ │         │  Ward Tree: 5 subtopics     │
│ │ [Pin as Essential]     │ │         ├─────────────────────────────┤
│ │ [Exclude]              │ │         │ [ Collapse AI Inspector ]   │
│ └─────────────────────────┘ │         └─────────────────────────────┘
│ [ AI Inspector: OFF ]       │
├─────────────────────────────┤
│ [ Download Offline Pack ]   │
└─────────────────────────────┘
```

La acción primaria se mantiene con el inspector abierto. Tras completar y verificar la descarga, `Download Offline Pack` da paso a `Ready Offline` y `Open Reader`.

### 4.3 Pantalla `Pack Planner` en escritorio (`1280 px`) — proyector
- **Con `AI Inspector: OFF` (Estudiante):** columna editorial limpia con resumen humano del paquete, filtro por subtemas, tarjetas de lectura y tarjeta lateral compacta de almacenamiento + botón `Download Offline Pack`.
- **Con `AI Inspector: ON` (Sustentación):** vista partida de 2 columnas mostrando el paquete a la izquierda y el panel científico interactivo (RL vs Greedy + Mapa 2D SVD + NMF + Árbol Ward) a la derecha sin scroll horizontal:
```text
┌──────────┬─────────────────────────────────────────────────────────┐
│ [Quipu]  │ Automation in Peru                  [AI Inspector: ON] │
│          ├──────────────────────────────┬──────────────────────────┤
│ Explore  │ Bundle List                  │ Q-Learning vs Greedy     │
│ Library  │ ┌──────────────────────────┐ │ [Grouped Bar Chart]      │
│ Pending  │ │ALICIA · ES · Summary     │ ├──────────────────────────┤
│ Settings │ │arXiv · EN · 28 KB        │ │ Knowledge Map (SVD 2D)   │
│          │ │Wiki · EN · 11 KB         │ │ [Scatter Plot by KMeans] │
│          │ │DOAJ · EN · 5 KB          │ ├──────────────────────────┤
│          │ └──────────────────────────┘ │ NMF Topics & Ward Tree   │
│          │ [ Download Offline Pack ]    │                          │
└──────────┴──────────────────────────────┴──────────────────────────┘
```

---

## 5. Arquitectura de Componentes y Gestión de Estado (React + TypeScript)

| Tipo de estado | Tecnología elegida | Justificación |
|---|---|---|
| **Persistencia offline (fuente de verdad local)** | **IndexedDB (`idb`)** | Guarda paquetes, documentos, notas y versiones locales; mantiene `Pending` separado de la cola de telemetría |
| **Estado de UI y sesión actual** | **React Context / Zustand liviano** | Conectividad, presupuesto, tema visual, texto del buscador local y estado del inspector; no reutilizar texto libre en solicitudes de red |
| **Estado de servidor / fetch** | **Hooks tipados + `AbortController`** | Separar búsqueda por `topic_id` de carga PDF y telemetría. Estado de espera tras 3 s, timeout de 5 s por conector y resultado degradado en <6 s desde la selección, incluso si el servicio no responde |
| **Gráficas** | **Recharts + SVG** | Evaluación solo dentro de `AI Inspector` activo; operación solo en `/admin`. El indicador de espacio del estudiante no contiene métricas de modelos. |
