# 13 — Arquitectura de UI y Experiencia de Usuario por Rol (UX — Quipu v1.0)

> **Principio rector:** **Progressive Disclosure por Rol + Offline-First Confidence.** Un estudiante viajando en bus entre Puno e Ilave **no debe chocar contra gráficas de PCA ni jerga de Reinforcement Learning** para poder estudiar sin señal. La interfaz separa limpiamente qué ve cada tipo de usuario: flujo humano de **3 toques** para el Estudiante, cajón científico **`AI Inspector`** desplegable bajo demanda para la Docente/Investigador, flujo de carga PDF/Git para el Editor Académico y consola operativa aislada **`/admin`** para TI/MLOps. Toda la UI se redacta **100% en inglés** (requisito de rúbrica).

---

## 0. Matriz de Experiencia por Tipo de Usuario (Qué ve y qué NO ve cada rol)

| Perfil de usuario | Objetivo real | Qué ve en pantalla | Qué permanece oculto / diferido | Acceso / Navegación |
|---|---|---|---|---|
| **1. Student** *(modo por defecto)* | Buscar un tema, descargar un paquete liviano en **≤ 3 toques** y leer + tomar apuntes sin Internet | Buscador limpio, presupuesto simple (`Quick 15m` / `Deep 45m` / `MB`), lista agrupada por **subtemas legibles** (*"Balanced across 5 subtopics · 4 sources · 62 KB"*), botón directo **`Download Offline Pack`**, Lector editorial con apuntes locales, enlaces `Saved` / `Requires Internet` y cola `Pending` | **CERO jerga ML** (sin scatter PCA, sin términos Silhouette/MDP/NMF bloqueando la descarga) y sin pestañas `/admin` | Barra inferior móvil de 4 accesos (`Explore`, `Library`, `Pending`, `Settings`) o sidebar izquierda en escritorio |
| **2. Evaluator / Researcher** *(Docente / Jurado — Modo `AI Inspector`)* | Auditar que los modelos no supervisados y Q-Learning realmente superan a un ranking convencional | Activa el conmutador **`AI Inspector`** en el `Pack Planner` (o pulsa *"Why Quipu picked this pack"*) → se despliega el panel científico con: **Comparador Q-Learning vs Greedy**, **Knowledge Map (PCA 2D)**, **NMF Topics**, **Árbol Jerárquico (Ward)** y acceso a **`Guided Route (Peru → Lake Titicaca)`** | Controles destructivos de producción (rollback / promoción) | Toggle no intrusivo `AI Inspector` en cabecera/planificador (1 clic para encender o apagar) |
| **3. Academic Editor** *(Docente / Curador)* | Incorporar separatas del curso, sílabos o colecciones verificadas | Botón **`+ Add Course PDF`** (≤ 10 MB) en `Explore` para sumar material propio al paquete local + Pull Requests sobre `data/curated/` validados por CI | No requiere panel CMS aparte ni acceso a actividad de alumnos | Acción directa en `Explore` + flujo Git |
| **4. IT / MLOps Admin** *(Operador TI)* | Vigilar salud del sistema, frenar lotes tóxicos, auditar Champion–Challenger y hacer rollback | Cabecera fija de entorno (`Demo` / `Pilot` / `Production`) + 4 pestañas operativas: `Telemetry & Quarantine` (Isolation Forest), `Champion vs Challenger` (Bootstrap 95% + McNemar), `Model Registry & Rollback` (curva K-Means) y `Pipelines & Chaos Tests` | Apuntes privados y texto libre de búsquedas de estudiantes | Ruta dedicada `/admin` (fuera de la barra inferior del estudiante; acceso vía `Settings -> IT Console` o URL directa con `X-Admin-Key`) |

---

## 1. Arquitectura de Información (Sitemap y Navegación)

```mermaid
flowchart TD
    ROOT["Quipu PWA Shell\n(Header Status Pill: Online / Offline\n+ Model Version Badge)"]
    ROOT --> EXP["/explore\nSmart Search & Guided Route"]
    ROOT --> LIB["/library\nSaved Offline Packs"]
    ROOT --> PEN["/pending\nMissed Offline Readings"]
    ROOT --> SET["/settings\nStorage · Privacy Opt-In · Versions"]
    ROOT --> ADM["/admin (X-Admin-Key)\nMLOps Control Plane"]

    EXP --> PLAN["/planner/:queryId\nAI Pack Planner (RL vs Greedy)\n+ PCA Map + NMF + Tree"]
    PLAN -->|Download Verified Pack| LIB
    LIB --> READ["/reader/:packId/:docId\nEditorial Reader + Local Notes\n+ Saved/Online Links"]
    READ -->|Click Missing Link Offline| PEN
    PEN -->|Reconnect -> Download Now| LIB
```

- **Navegación móvil (`< 768 px`):** Barra inferior fija (*Bottom Tab Bar*) con 4 destinos primarios (`Explore`, `Library`, `Pending` con contador, `Settings`) + acceso discreto `IT Console` en la cabecera/Settings. Altura `64 px + env(safe-area-inset-bottom)`.
- **Navegación escritorio (`>= 1024 px`):** Barra lateral izquierda fija (`240 px`) con logo vectorial `quipu-mark-light.svg` / `quipu-mark-dark.svg`, los 4 destinos de estudiante + separador inferior hacia `Admin MLOps`.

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
| `--status-pending` | `#D97706` | `#F59E0B` | Insignia `Requires Internet` / `Waiting` |
| `--status-danger` | `#B91C1C` | `#F87171` | `Rejected` / `Quarantined` / `QuotaExceeded` |

### Capa 3 — Tipografía y Escala Espacial
- **UI & Datos:** `Inter` (o sistema sans) con `font-variant-numeric: tabular-nums` obligatorio en tablas de métricas, bytes, porcentajes y timestamps.
- **Lector Editorial (`Reader`):** `Newsreader` / `Georgia` serif opcional (conmutador `Sans / Serif`), `line-height: 1.72`, `max-width: 68ch` (`max-w-prose`) para lectura prolongada sin fatiga en viaje.
- **Ritmo espacial:** base `4 px` (`8 / 12 / 16 / 24 / 32 px`), radios `12 px` en tarjetas, `9999 px` en pills de estado, objetivos táctiles `>= 48×48 px`.

---

## 3. Los 4 Flujos Principales de Experiencia de Usuario (User Journeys)

### Journey A — Descubrimiento y Empaquetado Predictivo (Online)
1. El estudiante abre `/explore`, ve el badge `Online · Live Sources` y escribe *"Automation models applied in Peru"* (o toca uno de los 5 chips sugeridos).
2. Ajusta `Budget: 250 KB`, `Languages: EN + ES` (y opcionalmente adjunta un PDF propio).
3. En `< 3.5 s` se abre `/planner`: ve de entrada el banner comparativo **`Q-Learning Pack: 5/5 Topics · 4/4 Sources · +9.7% Utility vs Greedy`**, puede explorar `Bundle List`, `Knowledge Map (PCA 2D)` y `Topics (NMF + Ward)`, fijar o retirar un artículo y pulsar **`Download Offline Pack`**.
4. La barra de descarga avanza archivo por archivo, valida **SHA-256** localmente y muestra **`Ready Offline ✓`** con botón directo **`Open Reader`**.

### Journey B — Lectura Real en Modo Avión (Prueba Estrella de la Exposición)
1. La docente apaga Wi-Fi y datos móviles, cierra por completo la app y la reabre desde el ícono de **Quipu** en la pantalla de inicio.
2. El Service Worker sirve el App Shell al instante; la cabecera cambia automáticamente a **`Offline Mode · Local Library Active`** (`aria-live="polite"`).
3. Abre el paquete en `/library` → lee un paper de arXiv y una tesis peruana de ALICIA → escribe un apunte local (guardado al instante en IndexedDB).
4. Toca un enlace marcado **`Requires Internet`** → aparece diálogo limpio explicando que el artículo no está descargado sin romper la lectura, con botón **`Save to Pending Queue`**.

### Journey C — Reconexión y Sincronización Responsable
1. Al volver Internet, la cabecera cambia a `Back Online`.
2. En `/pending`, aparece el artículo faltante con botón **`Download Now`** (acción independiente).
3. En `/settings`, el estudiante puede activar voluntariamente `Share anonymized telemetry` (apagado por defecto) y pulsar `Sync Telemetry Now`; si reenvía el mismo lote, la UI muestra la respuesta real idempotente (`already_received`).

### Journey D — Operación MLOps del Administrador TI (`/admin`)
1. El administrador ingresa su clave (`X-Admin-Key`) y observa la cabecera `Environment: Demo · Active: v1.0.0`.
2. Ejecuta **`Run CT — 20x Poisoned Batch`**: ve en vivo cómo **Isolation Forest** manda las sesiones tóxicas a cuarentena y cómo el Forest Plot de **Bootstrap 95% CI + McNemar** marca **`REJECTED`**, conservando `v1.0.0` intacto.
3. Prueba **`Rollback to Previous Stable`** con motivo obligatorio y verifica el registro inmutable en `Audit Log`.

---

## 4. Wireframes Estructurales (Móvil `375 px` vs Escritorio `1280 px`)

### 4.1 Pantalla `Pack Planner` en Móvil (`375 px`) — Vista Estudiante vs `AI Inspector` ON
```text
  [A] VISTA ESTUDIANTE (Por defecto)      [B] AI INSPECTOR ON (Docente/Jurado)
┌─────────────────────────────┐         ┌─────────────────────────────┐
│ ← Study Pack   52.8 / 60 KB │         │ ← Study Pack  [AI Insp: ON] │
├─────────────────────────────┤         ├─────────────────────────────┤
│ Automation models in Peru   │         │ RL vs Greedy  +9.7% Utility │
│ 8 readings · 5 subtopics    │         │ Topics: 5/5   Sources: 4/4  │
│ ~18 min read · 4 sources    │         ├─────────────────────────────┤
├─────────────────────────────┤         │ [Compare] [PCA 2D] [Topics] │
│ Subtopics covered:          │         │  ┌───────────────────────┐  │
│ [RPA][Peru Labor][Industry] │         │  │  Scatter PCA 2D /     │  │
│                             │         │  │  RL vs Greedy Chart   │  │
│ ┌─────────────────────────┐ │         │  └───────────────────────┘  │
│ │ RPA in Peru Banking [ES]│ │         │  NMF: automation, perú...   │
│ │ ALICIA · Summary · 8 KB │ │         │  Ward Tree: 5 subtopics     │
│ │ [Pin] [Remove]          │ │         ├─────────────────────────────┤
│ └─────────────────────────┘ │         │ [ Collapse AI Inspector ]   │
│ [ Why Quipu picked this ]   │         └─────────────────────────────┘
├─────────────────────────────┤
│ [ Download Offline Pack ]   │
└─────────────────────────────┘
```

### 4.2 Pantalla `Pack Planner` en Escritorio (`1280 px` — Proyector de Sustentación)
- **Con `AI Inspector: OFF` (Estudiante):** columna editorial limpia con resumen humano del paquete, filtro por subtemas, tarjetas de lectura y tarjeta lateral compacta de almacenamiento + botón `Download Offline Pack`.
- **Con `AI Inspector: ON` (Sustentación):** vista partida de 2 columnas mostrando el paquete a la izquierda y el panel científico interactivo (RL vs Greedy + Mapa 2D PCA + NMF + Árbol Ward) a la derecha sin scroll horizontal:
```text
┌──────────┬─────────────────────────────────────────────────────────┐
│ [Quipu]  │ "Automation models applied in Peru"  [AI Inspector: ON] │
│          ├──────────────────────────────┬──────────────────────────┤
│ Explore  │ Bundle List (Q-Learning)     │ RL vs Greedy Comparison  │
│ Library  │ ┌──────────────────────────┐ │ [Grouped Bar Chart]      │
│ Pending  │ │★ Doc 1 [ALICIA · ES] 8KB │ ├──────────────────────────┤
│ Settings │ │★ Doc 2 [arXiv · EN] 28KB │ │ Knowledge Map (PCA 2D)   │
│ ──────── │ │★ Doc 3 [Wiki · EN]  11KB │ │ [Scatter Plot by KMeans] │
│ IT Admin │ │★ Doc 4 [DOAJ · EN]   5KB │ ├──────────────────────────┤
│          │ └──────────────────────────┘ │ NMF Topics & Ward Tree   │
│ v1.0.0   │ [ Download Offline Pack ]    │ [Storage Gauge 52/60 KB] │
└──────────┴──────────────────────────────┴──────────────────────────┘
```

---

## 5. Arquitectura de Componentes y Gestión de Estado (React + TypeScript)

| Tipo de estado | Tecnología elegida | Justificación |
|---|---|---|
| **Persistencia offline (fuente de verdad local)** | **IndexedDB (`idb`)** | Sobrevive al cierre completo de la app y modo avión (paquetes, docs, notas, pending, outbox, versión local) |
| **Estado de UI y sesión actual** | **React Context / Zustand liviano (~1 KB)** | Estado de conectividad (`online/offline`), búsqueda activa, presupuesto y preferencias de tema sin complejidad de Redux |
| **Estado de servidor / fetch** | **Hooks tipados + `AbortController`** | Manejo explícito de timeouts (`5 s`), estado `waking_up` (>3 s) y degradación a `localSearch` |
| **Gráficas** | **Recharts (~55 KB gzip) + SVG puro** | Precaché rápido en Service Worker, responsive nativo y cero bloqueo del hilo principal |
