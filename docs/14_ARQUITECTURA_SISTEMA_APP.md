# 14 — Arquitectura del Sistema de la Aplicación (Modelo C4 y Flujos de Ejecución)

> **Estilo arquitectónico:** **Arquitectura Limpia / Modular desacoplada (Hexagonal ligera)** en backend y **Arquitectura Offline-First reactiva** en frontend PWA. Cada capa se comunica mediante contratos tipados (Pydantic / TypeScript) para aislar fallos de APIs externas, permitir pruebas determinísticas en CI y garantizar continuidad sin Internet.
> **Frontera de red:** El dispositivo ejecuta la búsqueda libre y su ranking. La API solo recupera resultados de temas curados seleccionados explícitamente; planificación, descargas y `Pending` trabajan con IDs de catálogo.

---

## 1. Nivel C1 — Diagrama de Contexto del Sistema

```mermaid
flowchart LR
    STU["Student\n(Mobile PWA / Desktop)"] -->|Búsqueda libre, lectura y apuntes locales| PWA["Quipu PWA"]
    PWA <-->|"Temas y documentos por ID; telemetría opt-in"| QUIPU["Quipu Backend\n(FastAPI + ML/RL + MLOps)"]
    ADM["IT / MLOps Admin\n(Console /admin)"] -->|Auditoría, CT, Piloto,\nRollback| QUIPU
    ED["Academic Editor\n(Git PR / PDFs)"] -->|Catálogo / PDFs| GH["GitHub Repo +\nActions (CI/CD/CT)"]
    GH -->|Deploy & Release| QUIPU
    QUIPU -->|"Términos curados por ID; 1 req/conector + caché"| EXTS["7 Fuentes Abiertas\nWiki · Wikibooks · arXiv\nALICIA · LA Ref · DOAJ · CrossRef"]
```

---

## 2. Nivel C2 — Arquitectura de Contenedores y Topología en la Nube

```mermaid
flowchart TB
    subgraph CLIENT["Dispositivo del Usuario (Celular / Laptop)"]
        PWA["Quipu PWA\nReact 19 + Vite + TS + Tailwind\nTexto libre y ranking local"]
        SW["Service Worker\nWorkbox App Shell Cache"]
        IDB["IndexedDB (offgrid_db_v1)\nPacks · Docs · Notes · Pending · Outbox"]
        PWA <--> SW
        PWA <--> IDB
    end

    subgraph EDGE["Edge CDN — Vercel (HTTPS, 0 cold start)"]
        CDN["Static Assets + Manifest PWA\n(forless01)"]
    end

    subgraph CLOUD["Compute — Azure Container Apps (Consumption Free Grant)"]
        API["FastAPI Service (Python 3.11, linux/amd64)\n<= 250 MB RAM · 0.5-1.0 vCPU"]
        CACHE["Caché por entorno y tema (TTL 30 min)\n+ Snapshot Fallback por fuente"]
        ML["ML/RL: corpus curado, planificación y CT\nBM25 · TF-IDF · SVD · NMF · KMeans · Ward · Q-Learning · IsoForest"]
        API <--> CACHE
        API <--> ML
    end

    subgraph DATA["Persistencia — Supabase PostgreSQL 17 (sa-east-1 São Paulo)"]
        PG["6 tablas; aislamiento demo / pilot / prod\nReleases (un activo por entorno) · Decisions · Packs\nEvents · Batches · Audit"]
    end

    subgraph OPS["Automatización — GitHub Actions (ForLess01)"]
        CI["CI: uv en backend/; pnpm en frontend/"]
        CD["CD: PWA en Vercel; imagen GHCR en Azure Container Apps"]
        CT["CT: Feature Store + IsoForest + Champion-Challenger"]
        MON["Monitoring: Cron /api/health"]
    end

    PWA -->|HTTPS Static Load| CDN
    PWA <-->|"REST TLS: IDs y telemetría opt-in; sin texto libre"| API
    API <-->|"SQL TLS; ACL y RLS por entorno"| PG
    CT -->|Artifacts & Release Metadata| PG
    CD --> CDN
    CD --> API
```

---

## 3. Nivel C3 — Arquitectura Modular Interna (Backend & Frontend)

### 3.1 Backend (`backend/app/`) — Separación por capas (Clean Architecture)

| Capa | Carpeta | Responsabilidad exacta | Regla de dependencia |
|---|---|---|---|
| **Presentation / HTTP** | `app/api/` | Routers FastAPI, esquemas cerrados, ACL por operación y entorno, `X-Admin-Key` en administración, errores sin reflejar payloads | Solo llama a `app/services/` (nunca consulta DB ni APIs externas directo) |
| **Application / Use Cases** | `app/services/` | Orquestación de casos de uso: `SearchOrchestrator`, `PackPlannerService`, `PackBuilderService`, `TelemetryIngestService`, `CTGovernanceService` | Coordina `domain/` + puertos de `infrastructure/` |
| **Domain / ML & Rules** | `app/ml/` y `app/mlops/` | Ranking del tema curado y clustering, Q-Learning, Isolation Forest, filtro de eventos, Champion–Challenger y reglas de rollout | **Cero dependencias de HTTP o base de datos** (100% testeable en milisegundos con `pytest`) |
| **Infrastructure / Adapters** | `app/connectors/` y `app/db/` | Consultas curadas por ID, rate limits, caché TTL 30 min y fallback por fuente; extracción editorial y de fuentes; repositorios PostgreSQL/SQLite | Implementa interfaces consumidas por `services/` |

### 3.2 Frontend (`frontend/src/`) — Capas Offline-First

| Capa | Carpeta | Responsabilidad exacta |
|---|---|---|
| **App Shell & Routing** | `src/app/` | Enrutador (`Explore`, `Planner`, `Library`, `Reader`, `Pending`, `Settings`, `Admin`), detector reactivo `useOnlineStatus()`, registro PWA y `ErrorBoundary` |
| **Feature Modules** | `src/features/` | Módulos autónomos por dominio (`search/`, `planner/`, `library/`, `reader/`, `pending/`, `settings/`, `admin/`) |
| **Offline Engine** | `src/offline/` | IndexedDB por entorno; `sha256.ts` y `packDownloader.ts` para confirmar paquetes; `localSearch.ts` para texto libre y ranking en el dispositivo; `syncEngine.ts` conserva sesión, orden local y deduplicación en reintentos opt-in |
| **Design System UI** | `src/components/` | Componentes puros accesibles (`Button`, `Badge`, `Card`, `BottomNav`, `Sidebar`, `StatusPill`, `ChartCard`) + las 8 gráficas en `src/components/charts/` |
| **API Client** | `src/api/` | Cliente tipado con timeout, detección de cold start y estado por fuente; no serializa entrada libre, apuntes, PDFs privados ni ranking local |

---

## 4. Flujos críticos de ejecución y resiliencia

### 4.1 Búsqueda libre local y recuperación federada (anti-`429`)
```mermaid
sequenceDiagram
    participant U as Student PWA
    participant L as Índice local
    participant A as FastAPI /api/search
    participant C as TTL Cache (30m)
    participant R as Rate Limiter + Connectors
    participant S as Snapshot Fallback
    participant M as Ranking del tema curado

    alt Estudiante escribe texto libre
        U->>L: Buscar y ordenar en el dispositivo
        L-->>U: Resultados locales, sin solicitud a la API
    else Estudiante elige un tema curado
        U->>A: POST /api/search (topic_id, languages, sources, max_results)
        A->>C: Buscar por entorno, versión de catálogo y filtros validados
        C-->>A: Resultados TTL disponibles por fuente
        opt Faltan fuentes solicitadas
            A->>R: Resolver términos del catálogo por ID, timeout de 5 s por conector
            R-->>A: Resultados y estado por fuente
            A->>C: Guardar respuestas válidas
            opt Hay fuentes fallidas sin caché TTL
                A->>S: Buscar el mismo tema, idioma y fuente
                S-->>A: Snapshot o fuente no disponible
            end
        end
        alt Hay resultados o todas las fuentes utilizables respondieron sin coincidencias y sin fallos
            A->>M: Deduplicar y ordenar por el tema, elaborar gráficas
            M-->>A: Resultados del catálogo
            A-->>U: 200 con docs, source_status y source_mode (live / partial_fallback / cached_fallback)
        else Hay fallos y no hay resultados utilizables
            A-->>U: 503, mantener búsqueda local
        end
    end
```

El contrato de [búsqueda y paquetes](06_CONTRATOS_API_Y_BASE_DE_DATOS.md#21-validación-y-degradación-de-búsqueda-y-paquetes) define los cinco IDs, esquemas y estados. `POST /api/pack/plan` resuelve documentos por ID en el backend, nunca por texto enviado por el estudiante. El presupuesto y el tope configurable de hasta `25 MB` (`25 000 000` bytes) también se verifican sobre la descarga real.

### 4.2 Máquina de estados Offline y Actualización Segura de Modelo
```mermaid
stateDiagram-v2
    [*] --> OnlineReady
    OnlineReady --> PreparingPack: User clicks Download Pack
    PreparingPack --> VerifyingSHA: All files fetched
    PreparingPack --> OfflineActive: Network drop (previous packs intact)
    PreparingPack --> OnlineReady: Budget or quota exceeded (previous packs intact)
    VerifyingSHA --> ReadyOffline: 100% SHA-256 match (atomic IDB commit)
    VerifyingSHA --> OnlineReady: Hash mismatch (discard temp)
    ReadyOffline --> OfflineActive: Device loses network (Airplane Mode)
    OfflineActive --> OfflineActive: Read and search locally; queue document or selected topic IDs
    OfflineActive --> OnlineReady: Connection restored; Pending stays queued
    OnlineReady --> ResolvingPending: User requests Pending
    ResolvingPending --> PreparingPack: Plan and download document IDs within limits
    ResolvingPending --> OnlineReady: Show topic results or keep failed items queued
```

`Pending` persiste por entorno y un documento solo se marca descargado tras verificar SHA-256. Resolver un tema muestra resultados y no confirma un paquete. La telemetría opt-in se sincroniza de forma separada: `session_token` efímero, `elapsed_ms` monotónico relativo y orden por `local_seq`; `received_at` no ordena interacciones. El backend cuenta intentos antes de deduplicar y CT consume solo el snapshot de eventos únicos aceptados.

La PWA consulta el manifest de su entorno, comprueba compatibilidad y conserva la última versión local verificada hasta validar la nueva. El manifest (`release_id`, `catalog_version`, `artifact_sha256`) y salud (`active_release`, `catalog_version`, `db_ok`) consultan el mismo puntero; el manifest de descarga verifica archivos del paquete, no el modelo.

---

## 5. Fronteras de seguridad y configuración

- **CORS y ACL:** Solo el origen Vercel habilitado para el entorno (y `localhost` en desarrollo). CORS no autoriza operaciones: el backend fija el ámbito `demo`/`pilot`/`prod` y comprueba ACL y pertenencia del recurso en cada operación, incluidos salud, manifest, cachés, ingesta, CT y administración.
- **Autenticación administrativa:** `/api/admin/*` exige `X-Admin-Key` del entorno, validada en tiempo constante contra credenciales inyectadas en Azure Container Apps. No se embebe en el frontend, código fuente ni Git.
- **Rollout auditable:** un único activo por entorno; cambios de puntero y auditoría se confirman juntos. `PROPOSE_PILOT` no cambia `prod`; la promoción exige evidencia de piloto sano para el mismo artefacto, Champion vigente y filtros estadísticos aprobados. Véase el [contrato de rollout](06_CONTRATOS_API_Y_BASE_DE_DATOS.md#23-salud-manifest-y-promoción).
- **Privacidad y límites:** notas, texto o ranking libre, GPS e IP no se envían como datos de aplicación. PDFs limitados a `10 MB` (privados solo locales; el endpoint es editorial), búsqueda federada a `40` resultados, telemetría a `500` eventos por petición. El contenido se renderiza como texto estructurado o Markdown sanitizado, sin HTML crudo.
