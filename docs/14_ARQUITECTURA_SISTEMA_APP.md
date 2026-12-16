# 14 — Arquitectura del Sistema de la Aplicación (Modelo C4 y Flujos de Ejecución)

> **Estilo arquitectónico:** **Arquitectura Limpia / Modular desacoplada (Hexagonal ligera)** en backend y **Arquitectura Offline-First reactiva** en frontend PWA. Cada capa se comunica mediante contratos tipados (Pydantic / TypeScript) para aislar fallos de APIs externas, permitir pruebas determinísticas en CI y garantizar continuidad sin Internet.

---

## 1. Nivel C1 — Diagrama de Contexto del Sistema

```mermaid
flowchart LR
    STU["Student\n(Mobile PWA / Desktop)"] -->|Búsqueda, Lectura Offline,\nApuntes, Telemetría opt-in| QUIPU["Quipu System\n(PWA + FastAPI + ML/RL + MLOps)"]
    ADM["IT / MLOps Admin\n(Console /admin)"] -->|Auditoría, CT, Piloto,\nRollback| QUIPU
    ED["Academic Editor\n(Git PR / PDFs)"] -->|Catálogo / PDFs| GH["GitHub Repo +\nActions (CI/CD/CT)"]
    GH -->|Deploy & Release| QUIPU
    QUIPU -->|HTTPS Rate-Limited\n1 req/conector + Cache| EXTS["7 Fuentes Abiertas\nWiki · Wikibooks · arXiv\nALICIA · LA Ref · DOAJ · CrossRef"]
```

---

## 2. Nivel C2 — Arquitectura de Contenedores y Topología en la Nube

```mermaid
flowchart TB
    subgraph CLIENT["Dispositivo del Usuario (Celular / Laptop)"]
        PWA["Quipu PWA\nReact 19 + Vite + TS + Tailwind"]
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
        CACHE["TTL Query Cache (30 min)\n+ Snapshot Fallback JSON/Parquet"]
        ML["In-Process ML/RL Engine\nBM25 · TF-IDF · SVD · NMF · KMeans · Ward · Q-Learning · IsoForest"]
        API <--> CACHE
        API <--> ML
    end

    subgraph DATA["Persistencia — Supabase PostgreSQL 17 (sa-east-1 São Paulo)"]
        PG["6 Tablas Relacionales\nmodel_releases · decisions · packs\ntelemetry_events (UNIQUE) · batches · audit_log"]
    end

    subgraph OPS["Automatización — GitHub Actions (ForLess01)"]
        CI["CI: Pytest + Ruff + Playwright Offline"]
        CD["CD: Vercel + ghcr.io -> Azure Container Apps"]
        CT["CT: Feature Store + IsoForest + Champion-Challenger"]
        MON["Monitoring: Cron /api/health"]
    end

    PWA -->|HTTPS Static Load| CDN
    PWA <-->|REST JSON + CORS TLS| API
    API <-->|Pooled TLS SQL| PG
    CT -->|Artifacts & Release Metadata| PG
    CD --> CDN
    CD --> API
```

---

## 3. Nivel C3 — Arquitectura Modular Interna (Backend & Frontend)

### 3.1 Backend (`backend/app/`) — Separación por capas (Clean Architecture)

| Capa | Carpeta | Responsabilidad exacta | Regla de dependencia |
|---|---|---|---|
| **Presentation / HTTP** | `app/api/` | Routers FastAPI, validación Pydantic, autenticación `X-Admin-Key`, códigos HTTP y serialización | Solo llama a `application/` (nunca consulta DB ni APIs externas directo) |
| **Application / Use Cases** | `app/services/` | Orquestación de casos de uso: `SearchOrchestrator`, `PackPlannerService`, `PackBuilderService`, `TelemetryIngestService`, `CTGovernanceService` | Coordina `domain/` + puertos de `infrastructure/` |
| **Domain / ML & Rules** | `app/ml/` y `app/mlops/` | Lógica pura y determinística: ranking híbrido, clustering, Q-Learning, Isolation Forest, filtro de eventos, puerta Champion–Challenger, rollback | **Cero dependencias de HTTP o base de datos** (100% testeable en milisegundos con `pytest`) |
| **Infrastructure / Adapters** | `app/connectors/` y `app/db/` | Conectores HTTP con rate-limiter (`asyncio.Lock`/semáforo) + caché TTL 30 min + Snapshot Fallback, extractor `pypdf`/`arXiv HTML`, repositorios PostgreSQL/SQLite | Implementa interfaces consumidas por `services/` |

### 3.2 Frontend (`frontend/src/`) — Capas Offline-First

| Capa | Carpeta | Responsabilidad exacta |
|---|---|---|
| **App Shell & Routing** | `src/app/` | Enrutador (`Explore`, `Planner`, `Library`, `Reader`, `Pending`, `Settings`, `Admin`), detector reactivo `useOnlineStatus()`, registro PWA y `ErrorBoundary` |
| **Feature Modules** | `src/features/` | Módulos autónomos por dominio (`search/`, `planner/`, `library/`, `reader/`, `pending/`, `settings/`, `admin/`) |
| **Offline Engine** | `src/offline/` | Wrapper tipado `idbStore.ts`, `sha256.ts` (Web Crypto API), `packDownloader.ts` (escritura atómica), `localSearch.ts` (búsqueda sin red en IndexedDB) y `syncEngine.ts` (backoff exponencial + idempotencia) |
| **Design System UI** | `src/components/` | Componentes puros accesibles (`Button`, `Badge`, `Card`, `BottomNav`, `Sidebar`, `StatusPill`, `ChartCard`) + las 8 gráficas en `src/components/charts/` |
| **API Client** | `src/api/` | Cliente tipado `fetch` con timeout configurable, detección de cold-start y degradación automática a modo offline |

---

## 4. Flujos críticos de ejecución y resiliencia

### 4.1 Flujo de búsqueda resiliente (Online con protección anti-`429`)
```mermaid
sequenceDiagram
    participant U as Student PWA
    participant A as FastAPI /api/search
    participant C as TTL Cache (30m)
    participant R as Rate Limiter + Connectors
    participant S as Snapshot Fallback
    participant M as ML Engine

    U->>A: POST /api/search (query, budget, langs)
    A->>C: Lookup normalized(query + langs + sources)
    alt Cache Hit (< 30 min)
        C-->>A: Cached docs (< 5 ms)
    else Cache Miss
        A->>R: asyncio.gather(Wiki, Wikibooks, arXiv[Lock 3s], ALICIA[1/s], LA Ref, DOAJ, CrossRef, timeout=5s)
        alt >= 2 sources responded
            R-->>A: Live docs + partial status
            A->>C: Store in TTL cache
        else Total outage / timeout
            A->>S: Load pre-verified Snapshot Cache
            S-->>A: Fallback docs (source_mode="cached_fallback")
        end
    end
    A->>M: Deduplicate -> BM25+TFIDF+SVD -> NMF -> Auto-K KMeans -> Ward
    M-->>A: Ranked docs + 2D PCA + Topics + Tree (< 250 ms)
    A-->>U: JSON SearchResponse
```

### 4.2 Máquina de estados Offline y Actualización Segura de Modelo
```mermaid
stateDiagram-v2
    [*] --> OnlineReady
    OnlineReady --> PreparingPack: User clicks Download Pack
    PreparingPack --> VerifyingSHA: All files fetched
    PreparingPack --> OnlineReady: Network drop / QuotaExceeded (previous packs intact)
    VerifyingSHA --> ReadyOffline: 100% SHA-256 match (atomic IDB commit)
    VerifyingSHA --> OnlineReady: Hash mismatch (discard temp)
    ReadyOffline --> OfflineActive: Device loses network (Airplane Mode)
    OfflineActive --> OfflineActive: Read docs · Edit local notes · Queue missing links to Pending
    OfflineActive --> SyncPending: Connection restored
    SyncPending --> OnlineReady: User downloads Pending / Opt-in idempotent telemetry sync
```

---

## 5. Fronteras de seguridad y configuración

- **CORS estricto:** El backend solo acepta el origen HTTPS de producción (Vercel) y `localhost` en desarrollo.
- **Autenticación administrativa:** Todos los endpoints `/api/admin/*` exigen cabecera `X-Admin-Key` validada en tiempo constante (`hmac.compare_digest`) contra variable de entorno inyectada solo en Azure Container Apps (nunca embebida en el código fuente ni en Git).
- **Sanitización de contenidos externos:** Todo texto extraído de arXiv HTML, Wikipedia o PDFs propios se renderiza como texto estructurado / Markdown sanitizado (sin `dangerouslySetInnerHTML` crudo), eliminando riesgo XSS.
- **Límites defensivos de carga:** PDFs propios limitados a `10 MB`, consultas limitadas a `200` caracteres, lotes de telemetría acotados a `500` eventos por request.
