# Informe técnico de operación, mantenimiento e integración continua — Quipu

| Campo | Valor |
|---|---|
| Producto | **Quipu** — *Predictive Offline Knowledge Engine* |
| Asignatura | SIS320 Aprendizaje Automático, Unidad 2 — Universidad Nacional del Altiplano, Puno |
| Equipo | Grupo 5 — integrantes: `[Integrantes: pendiente]` |
| Fecha del informe | 16 de diciembre de 2026 |
| Repositorio | https://github.com/ForLess01/quipu (rama `main`) |
| PWA en producción | https://quipu-rouge.vercel.app |
| API en producción | https://quipu-api.ambitiousbay-38f6af96.eastus.azurecontainerapps.io |
| Video de la exposición | `[URL del video: pendiente]` |

Destinatario: el equipo de TI que asume el mantenimiento y la integración continua de Quipu. Cada afirmación
de este informe remite a un archivo del repositorio, a un comando o a una ejecución de GitHub Actions. Los
valores secretos (contraseñas, tokens, identificadores de suscripción, inquilino, cliente u organización) se
nombran solo por el nombre de la variable o del secreto que los contiene; nunca se transcriben.

---

## 1. Resumen ejecutivo

Quipu es una PWA *offline-first* que planifica, descarga y verifica paquetes de lectura académica. La lógica
inteligente combina aprendizaje no supervisado (ranking híbrido BM25/TF-IDF/SVD, clustering, Isolation Forest
para cuarentena de telemetría), aprendizaje por refuerzo (planificador Q-Learning bajo presupuesto de datos) y
un modelo de rutas guiadas entrenado con Wikispeedia/Clickstream.

Estado de producción al cierre de este informe:

- La PWA se sirve como sitio estático en **Vercel** y reenvía `/api/*` a la API, de modo que el navegador habla
  con un solo origen.
- La API (FastAPI + modelos) corre en **Azure Container Apps** a partir de una imagen `linux/amd64` publicada en
  **GHCR** y fijada por *digest*.
- La persistencia (registro de modelos, decisiones, telemetría, auditoría) vive en **Supabase PostgreSQL**
  (`sa-east-1`), con TLS `verify-full` y un rol de mínimo privilegio.
- El release activo es `bootstrap-route-v1`.
- Cuatro workflows de GitHub Actions cubren CI, entrega a producción con verificación y reversión automática,
  evaluación *champion–challenger* (entrenamiento continuo de demostración) y monitoreo periódico.
- `main` está protegida y exige los dos checks de CI. La entrega es automática después de un CI verde en `main`.

Verificación rápida:

```bash
curl https://quipu-api.ambitiousbay-38f6af96.eastus.azurecontainerapps.io/api/health
# {"status":"ok","db_ok":true,"active_release":"bootstrap-route-v1",...}
```

La API escala a cero réplicas: la primera petición tras un periodo inactivo tardó ≈14,5 s en la medición del
16/12/2026; en caliente, ≈0,7 s.

---

## 2. Arquitectura

```mermaid
flowchart LR
  subgraph Cliente
    U["Teléfono o navegador<br/>PWA + Service Worker + IndexedDB"]
  end
  subgraph Vercel
    V["Sitio estático de la PWA<br/>rewrite /api/* hacia la API"]
  end
  subgraph Azure["Azure Container Apps · rg-quipu · eastus"]
    A["quipu-api<br/>FastAPI + modelos ML<br/>0.5 vCPU / 1 GiB · réplicas 0-1"]
  end
  subgraph Supabase["Supabase · sa-east-1"]
    P[("PostgreSQL · esquema quipu<br/>registro, decisiones, telemetría, auditoría")]
  end
  subgraph GitHub
    CI["CI"]
    CD["Production delivery"]
    CT["Demo challenger evaluation"]
    MON["Production monitoring"]
    R["GHCR<br/>ghcr.io/forless01/quipu-backend"]
  end
  U -->|HTTPS| V
  V -->|"/api/*"| A
  A -->|"pooler de sesión · TLS verify-full<br/>rol quipu_api"| P
  CI -->|"workflow_run en main"| CD
  CD -->|"imagen por digest"| R
  R -->|"az containerapp update"| A
  CD -->|"vercel deploy --prebuilt + promote"| V
  MON -->|"smoke cada 6 h"| V
  MON -->|"smoke cada 6 h"| A
```

Componentes y responsabilidades:

| Componente | Responsabilidad | Fuente |
|---|---|---|
| PWA (React + Vite + Workbox) | Interfaz, almacenamiento offline en IndexedDB, verificación SHA-256 de paquetes, búsqueda y notas locales | `frontend/src/`, `frontend/vite.config.ts` |
| API FastAPI | Búsqueda, plan de paquete (Q-Learning), descarga, sugerencia de ruta, manifiesto del modelo, consola `/api/admin` | `backend/app/api/`, `backend/app/services/` |
| Modelos | Ranking híbrido, clustering, Isolation Forest, Q-Learning, rutas guiadas | `backend/app/ml/` |
| MLOps | Feature Store, *gate* champion–challenger, registro de releases, artefacto de rutas | `backend/app/mlops/`, `ml_pipelines/` |
| Persistencia | PostgreSQL en producción; SQLite en desarrollo local cuando `QUIPU_DATABASE_URL` no está definida | `backend/app/db/` |

Endpoints públicos (prefijo `/api`, `backend/app/api/public.py`): `GET /health`, `GET /manifest/latest`,
`POST /search`, `POST /pack/plan`, `POST /pack/download`, `GET /route/suggest`; además `POST /telemetry/sync`
(`backend/app/api/telemetry.py`). Endpoints administrativos (prefijo `/api/admin`, protegidos por la cabecera
`X-Admin-Key`, `backend/app/api/admin.py` y `backend/app/api/deps.py`): `GET /overview`, `POST /ct/run`,
`POST /rollout`, `POST /rollback`; y `POST /api/ingest/pdf` (`backend/app/api/ingest.py`).

`GET /api/health` ejecuta `SELECT 1` contra la base de datos y comprueba que exista un release servible; devuelve
`503` si cualquiera de las dos cosas falla (`backend/app/api/public.py`). Por eso es el punto de verificación de
todos los *smoke checks*.

---

## 3. Herramientas, plataformas y aplicaciones necesarias

### 3.1 Plataformas

| Plataforma | Uso en Quipu | Plan / límites relevantes | Recurso |
|---|---|---|---|
| GitHub | Código, Actions (CI/CD/CT/monitoreo), protección de rama, entornos y secretos | Repositorio público: minutos de Actions sin límite de cobro | `ForLess01/quipu` |
| GitHub Container Registry (GHCR) | Imágenes del backend | Paquete público, sin credenciales de *pull* | `ghcr.io/forless01/quipu-backend` |
| Azure Container Apps | Ejecución de la API | Azure for Students; plan Consumption; concesión gratuita mensual de 180k vCPU-s, 360k GiB-s y 2M peticiones con `minReplicas: 0` (`docs/12_LIMITACIONES_Y_RESTRICCIONES.md`) | App `quipu-api`, grupo `rg-quipu`, entorno `quipu-env`, región `eastus` |
| Supabase | PostgreSQL gestionado | Free: 500 MB de base, 5 GB/mes de egreso, pausa tras 7 días sin actividad (`docs/12_LIMITACIONES_Y_RESTRICCIONES.md`) | Proyecto `quipu`, `sa-east-1` |
| Vercel | Hosting estático de la PWA | Deployment Protection activa en URLs de despliegue no promovidas | Proyecto `quipu`, dominio `quipu-rouge.vercel.app` |

La región `eastus2` fue rechazada por la política de la suscripción Azure for Students; por eso la API está en
`eastus`.

### 3.2 Herramientas de desarrollo y sus versiones fijadas

Toolchain obligatorio: **`uv`** para Python y **`pnpm`** para el frontend. No se usan `pip`, `npm` ni `yarn`
(`AGENTS.md`, `README.md`).

| Capa | Herramienta | Versión | Fuente |
|---|---|---|---|
| Backend | Python | 3.11 (`>=3.11,<3.12`) | `backend/pyproject.toml` |
| Backend | uv | 0.11 (imagen), `astral-sh/setup-uv@v7` en CI | `backend/Dockerfile`, `.github/workflows/ci.yml` |
| Backend | FastAPI / Uvicorn | 0.168.1 / 0.57.0 | `backend/pyproject.toml` |
| Backend | Pydantic / pydantic-settings | 2.14.4 / 2.16.4 | `backend/pyproject.toml` |
| Backend | scikit-learn / NumPy / SciPy | 1.9.1 / 2.4.6 / 1.17.1 (máximos compatibles con Python 3.11, resueltos en `uv.lock`) | `backend/pyproject.toml`, `backend/uv.lock` |
| Backend | pandas / pyarrow | 3.1.2 / 26.0.1 | `backend/pyproject.toml` |
| Backend | psycopg (binary) | 3.3.10 | `backend/pyproject.toml` |
| Backend | pytest / pytest-asyncio / ruff | 9.2.0 / 1.5.0 / 0.17.7 | `backend/pyproject.toml` |
| Frontend | Node.js | 24 (CI y CD) | `.github/workflows/ci.yml`, `cd.yml` |
| Frontend | pnpm | 11.9.0 (`pnpm/action-setup@v6`) | `.github/workflows/ci.yml`, `cd.yml` |
| Frontend | React / React Router | 19.3.1 / 7.18.7 | `frontend/package.json` |
| Frontend | TypeScript / Vite | 7.0.2 / 8.4.4 | `frontend/package.json` |
| Frontend | vite-plugin-pwa / workbox-window | 2.0.0 / 7.4.1 | `frontend/package.json` |
| Frontend | Tailwind CSS | 4.3.5 | `frontend/package.json` |
| Frontend | Vitest / Playwright | 5.1.2 / 1.66.0 | `frontend/package.json` |
| Contenedor | Imagen base | `python:3.11-slim`, multi-etapa, usuario no root (UID 10001) | `backend/Dockerfile` |
| CI | PostgreSQL de servicio | `postgres:16` | `.github/workflows/ci.yml` |

### 3.3 Acciones de GitHub utilizadas

| Acción | Versión | Workflows |
|---|---|---|
| `actions/checkout` | v6 | todos |
| `astral-sh/setup-uv` | v7 | `ci.yml`, `cd.yml`, `ct_retrain.yml` |
| `actions/setup-node` | v6 | `ci.yml`, `cd.yml` |
| `pnpm/action-setup` | v6 | `ci.yml`, `cd.yml` |
| `actions/upload-artifact` | v4 | `cd.yml`, `ct_retrain.yml` |
| `docker/login-action` | v4 | `cd.yml` |
| `docker/build-push-action` | v7 | `cd.yml` |
| `azure/login` | v2 (OIDC, sin secreto de cliente) | `cd.yml` |

### 3.4 CLIs necesarias para operar

| CLI | Uso | Autenticación |
|---|---|---|
| `gh` | Ejecuciones, secretos y variables de GitHub, protección de rama | Sesión `gh auth login` del operador |
| `az` (+ extensión `containerapp`) | Revisiones, imagen, réplicas y secretos de la Container App | `az login` del operador; en CI, OIDC |
| `supabase` | Aplicar SQL al proyecto enlazado (`supabase db query --linked -f <archivo>`) vía Management API | `supabase login` + `supabase link` |
| `vercel` (vía `pnpm dlx vercel`) | Despliegue, promoción y reversión de la PWA | `VERCEL_TOKEN` |
| `docker` | Construcción local opcional de la imagen | — |
| `curl`, `jq`, `bash` | *Smoke checks* (`.github/scripts/smoke.sh`) | — |
| `security` (macOS) | Lectura de los secretos del operador guardados en el Llavero | Sesión local |

---

## 4. Organización del código fuente

```text
.
├── .github/
│   ├── workflows/        ci.yml · cd.yml · ct_retrain.yml · monitoring.yml
│   └── scripts/          smoke.sh · test-smoke.sh · check-gate.sh
├── backend/
│   ├── app/
│   │   ├── api/          routers FastAPI: public, admin, ingest, telemetry, deps (seguridad)
│   │   ├── connectors/   Wikipedia, arXiv, CrossRef, DOAJ, ALICIA, LA Referencia, VuFind; rate limit, caché, snapshot
│   │   ├── db/           postgres.py (TLS), sqlite.py, registry_sqlite.py, schema_postgres.sql, schema_sqlite.sql
│   │   ├── ml/           ranking, clustering, anomaly (Isolation Forest), packer (Q-Learning), route, metrics
│   │   ├── mlops/        feature_store, gate (champion–challenger), registry, stats, route_artifact
│   │   ├── services/     casos de uso: search, pack, route, ct, telemetry, ingest, doc_store
│   │   ├── main.py       composición de la aplicación
│   │   └── settings.py   configuración con prefijo QUIPU_
│   ├── certs/            supabase-prod-ca-2021.crt (CA raíz pública fijada)
│   ├── tests/            api, connectors, data, db, e2e, ml, mlops, pipelines, test_architecture.py
│   ├── Dockerfile        imagen multi-etapa linux/amd64
│   ├── pyproject.toml    dependencias y configuración de pytest/ruff
│   └── uv.lock
├── ml_pipelines/         build_feature_store, build_snapshots, train_candidate, simulate_batches,
│                         ct_protocol, bootstrap_champion, common
├── frontend/
│   ├── src/              app (layout, rutas, PWA), api (cliente tipado), components, features/*, offline
│   ├── e2e/              Playwright con API simulada (T-E2E-01..04, T-FE-02, T-FE-05)
│   ├── e2e-real/         Playwright contra la API FastAPI real (guided.spec.ts)
│   ├── vite.config.ts    PWA (Workbox autoUpdate) y proxy /api en desarrollo
│   └── package.json · pnpm-lock.yaml
├── data/
│   ├── feature_store/    parquet, catálogo guiado, manifest.json (SHA-256), auditorías de licencia
│   ├── raw/              wikispeedia, scifact, nanoscidocs, messirve_pe
│   ├── snapshots/        Snapshot Fallback por tema × idioma × fuente
│   └── README.md         fuentes, licencias y atribución
├── .dockerignore         contexto de imagen sin secretos ni estado local
└── README.md
```

Criterios de organización:

- **Arquitectura por capas dentro del backend.** `api/` solo traduce HTTP; `services/` orquesta casos de uso;
  `ml/` y `mlops/` contienen modelos y gobierno; `db/` y `connectors/` son adaptadores de infraestructura.
  `backend/tests/test_architecture.py` (9 pruebas) verifica que `app.ml` y `app.mlops` no dependan de HTTP,
  bases de datos ni de las capas externas.
- **Frontend por funcionalidad.** `frontend/src/features/` agrupa cada pantalla (`search` para Explore,
  `planner`, `library`, `reader`, `pending`, `settings`, `admin`, y `shared` para la lógica común) con sus
  pruebas al lado; `frontend/src/offline/` concentra IndexedDB y la verificación de integridad.
- **Pipelines de ML fuera de la API.** `ml_pipelines/` reutiliza `backend/app` pero corre como scripts por lotes
  (`uv run python ../ml_pipelines/<script>.py` desde `backend/`); la API no entrena en producción.
- **Datos versionados con integridad.** `data/feature_store/manifest.json` registra tamaño y SHA-256 de cada
  archivo; la prueba T-DATA-01 lo verifica (`data/README.md`).
- **Pruebas.** Backend: 486 pruebas en 31 archivos (`uv run pytest --collect-only`, 16/12/2026). Frontend:
  27 archivos de Vitest en `frontend/src/`, 6 specs de Playwright en `frontend/e2e/` y 1 en
  `frontend/e2e-real/`.

Archivos locales no publicados: `docs/`, `HANDOFF.md`, `AGENTS.md`, `skills/`, `odd/` y las carpetas de agentes
(`.claude/`, `.atl/`, etc.) están en `.gitignore` y no forman parte del repositorio remoto. El contexto de la
imagen Docker también los excluye (`.dockerignore`).

---

## 5. Consideraciones de despliegue inicial

El despliegue inicial se hizo una sola vez, en el orden siguiente. Una reinstalación desde cero debe respetar
el mismo orden, porque cada paso depende del anterior.

### 5.1 Base de datos (Supabase)

1. Crear el proyecto Supabase `quipu` en `sa-east-1`.
2. Aplicar el esquema sin necesidad de la contraseña de `postgres`, a través de la Management API:

   ```bash
   supabase link --project-ref <project-ref>
   supabase db query --linked -f backend/app/db/schema_postgres.sql
   ```

   El script crea el esquema `quipu`, revoca permisos a `PUBLIC` y crea `model_releases`, `decisions`, `packs`,
   `telemetry_batches`, `telemetry_events` y `admin_audit_log`. CI aplica exactamente el mismo archivo a un
   PostgreSQL desechable en cada ejecución, de modo que un error en el DDL aparece antes de producción.
3. Crear el rol de la aplicación `quipu_api` con mínimo privilegio:

   ```sql
   CREATE ROLE quipu_api LOGIN CONNECTION LIMIT 15 PASSWORD 'SCRAM-SHA-256$4096:<verificador>';
   GRANT USAGE ON SCHEMA quipu TO quipu_api;
   GRANT SELECT, INSERT, UPDATE ON ALL TABLES IN SCHEMA quipu TO quipu_api;
   GRANT USAGE ON ALL SEQUENCES IN SCHEMA quipu TO quipu_api;
   ```

   **Por qué:** la API solo necesita leer, insertar y actualizar. Sin DDL, `DELETE` ni `TRUNCATE`, una
   vulnerabilidad en la API no puede borrar el registro de modelos ni la bitácora de auditoría. Los permisos se
   comprobaron intentando operaciones prohibidas, que fueron denegadas. El rol se creó con un **verificador
   SCRAM-SHA-256** calculado en la máquina del operador: la contraseña en texto plano nunca salió de esa
   máquina ni pasó por la Management API. Se optó por un rol dedicado porque la contraseña original de
   `postgres` no se conservó tras la creación del proyecto (la sesión se interrumpió) y no hacía falta
   restablecerla.

4. Cadena de conexión de la API (pooler de sesión de Supabase):

   ```text
   postgresql://quipu_api.<project-ref>:<contraseña>@aws-0-sa-east-1.pooler.supabase.com:5432/postgres
     ?sslmode=verify-full&sslrootcert=/srv/certs/supabase-prod-ca-2021.crt
   ```

   **Por qué `verify-full` y una CA fijada:** `connect_postgres` rechaza cualquier conexión PostgreSQL que no
   sea de *loopback* si no usa `sslmode=verify-full` (`backend/app/db/postgres.py`). El pooler de Supabase
   encadena a la CA privada "Supabase Root 2021 CA", que no está en los almacenes de confianza del sistema. El
   certificado se descargó por HTTPS desde Supabase y su huella SHA-256 (`807025ad…cafa`) coincidió con la raíz
   que presenta el pooler; se versionó en `backend/certs/supabase-prod-ca-2021.crt`, se copia a la imagen en
   `/srv/certs/` (commit `918465d`) y la prueba
   `test_bundled_supabase_root_ca_matches_the_pinned_fingerprint` de `backend/tests/pipelines/test_dockerfile.py`
   falla si alguien lo reemplaza.

### 5.2 Imagen del backend (GHCR)

La imagen se construye con el contexto en la **raíz del repositorio** (necesita `data/` junto a `backend/`):

```bash
docker build --platform linux/amd64 -f backend/Dockerfile -t ghcr.io/forless01/quipu-backend .
```

Contenido de la etapa final (`backend/Dockerfile`): el entorno virtual, `backend/app`, `data/feature_store`,
`data/raw/wikispeedia`, `data/snapshots` y la CA de Supabase. No incluye pruebas, documentación, cachés,
`.env` ni claves. Usa un usuario sin privilegios, expone el puerto 8000 y define un `HEALTHCHECK` sobre
`/api/health`. Variables fijadas en la imagen: `QUIPU_ENV=prod`, `QUIPU_DATA_DIR=/srv/data`,
`QUIPU_DB_PATH=/srv/var/quipu.sqlite3`. Los secretos se inyectan en tiempo de ejecución, nunca en la imagen.

En producción la imagen la publica el job `publish-image` de `Production delivery`, etiquetada con el SHA del
commit; el despliegue la referencia por **digest** inmutable. El paquete GHCR es público, por lo que Azure no
necesita credenciales de registro.

### 5.3 Primer campeón del modelo

`ml_pipelines/bootstrap_champion.py` tiene dos modos:

- **Preparar** (sin `--register`): entrena el modelo de rutas solo con el *split* de entrenamiento, escribe
  `route_model.json` y `metadata.json` (SHA-256, versión de catálogo, huella del Feature Store, métricas). Lo
  ejecuta el job `publish-image` y sube el resultado como artefacto `initial-champion-<sha>`.
- **Registrar** (`--register`): vuelve a verificar el artefacto exacto (SHA-256 y métricas recalculadas) y lo
  registra como release activo del entorno. Nunca reentrena en la máquina del operador. Si el entorno ya tiene
  otro release activo, se niega.

El campeón inicial `bootstrap-route-v1` se registró en el entorno `prod` con el artefacto exacto de la ejecución
`49842749000` (SHA-256 del artefacto `477f7409…`; aciertos top-5 de ruta: 4854 de 7549):

```bash
cd backend
QUIPU_ENV=prod QUIPU_DATABASE_URL=<DSN de quipu_api> \
  uv run --frozen python ../ml_pipelines/bootstrap_champion.py --register --artifacts <carpeta del artefacto>
```

### 5.4 API (Azure Container Apps)

Configuración vigente de `quipu-api`:

| Parámetro | Valor |
|---|---|
| Grupo de recursos / entorno / región | `rg-quipu` / `quipu-env` / `eastus` |
| Recursos | 0.5 vCPU, 1 GiB |
| Réplicas | `minReplicas: 0`, `maxReplicas: 1` |
| Modo de revisiones | `Single` |
| Imagen | `ghcr.io/forless01/quipu-backend@sha256:<digest>` |
| Ingreso | externo, puerto 8000 |
| Secretos de la app | `database-url`, `admin-key` |
| Variables | `QUIPU_DATABASE_URL` → `secretref:database-url`; `QUIPU_ADMIN_KEY` → `secretref:admin-key`; `QUIPU_ENV=prod` |

Comando de referencia equivalente a esa configuración (los valores entre `<>` se toman del Llavero del operador):

```bash
az containerapp create -n quipu-api -g rg-quipu --environment quipu-env \
  --image ghcr.io/forless01/quipu-backend@sha256:<digest> \
  --cpu 0.5 --memory 1.0Gi --min-replicas 0 --max-replicas 1 \
  --ingress external --target-port 8000 --revisions-mode single \
  --secrets database-url=<DSN> admin-key=<clave> \
  --env-vars QUIPU_ENV=prod QUIPU_DATABASE_URL=secretref:database-url QUIPU_ADMIN_KEY=secretref:admin-key
```

El paso `Require a stable API with production database credentials` de `cd.yml` comprueba precisamente esta
forma (revisión única, revisión lista, un solo contenedor y `QUIPU_DATABASE_URL` como `secretRef`) antes de
cada despliegue; si alguien la altera, la entrega se detiene.

**Por qué escala a cero:** mantiene el consumo dentro de la concesión gratuita de Azure for Students. El costo es
el arranque en frío (≈14,5 s medidos). Para la exposición se sube `minReplicas` a 1 (ver §7.6).

### 5.5 PWA (Vercel)

El primer despliegue fue manual; los siguientes los hace `cd.yml`. La PWA se construye como salida estática de
Vercel (Build Output API v3) con tres rutas: `/api/(.*)` hacia la API, archivos del sistema y, por último,
`index.html` para el enrutado del cliente. El dominio de producción es `quipu-rouge.vercel.app`; el nombre
`quipu.vercel.app` pertenece a otra cuenta.

### 5.6 Configuración de GitHub

Inventario por nombre (ningún valor aparece en este informe):

| Nombre | Tipo | Ámbito | Uso |
|---|---|---|---|
| `DEPLOY_PRODUCTION` | variable | repositorio | Interruptor de entrega y monitoreo (`true`) |
| `API_URL` | variable | repositorio | Origen HTTPS de la API para *smoke checks* y rewrite |
| `WEB_URL` | variable | repositorio | Origen HTTPS de la PWA |
| `AZURE_CLIENT_ID`, `AZURE_TENANT_ID`, `AZURE_SUBSCRIPTION_ID` | variables | entorno `production` | `azure/login` por OIDC |
| `AZURE_CONTAINER_APP`, `AZURE_RESOURCE_GROUP` | variables | entorno `production` | Destino del despliegue |
| `VERCEL_ORG_ID`, `VERCEL_PROJECT_ID` | variables | entorno `production` | Proyecto Vercel |
| `VERCEL_TOKEN` | secreto | entorno `production` | CLI de Vercel; creado por el usuario en el panel de Vercel (la sesión del CLI no puede emitir tokens) |
| `VERCEL_AUTOMATION_BYPASS_SECRET` | secreto | entorno `production` | Cabecera `x-vercel-protection-bypass` para verificar despliegues protegidos; generado con la API de Vercel `PATCH /v1/projects/{id}/protection-bypass` |

Decisiones no obvias:

- **`DEPLOY_PRODUCTION`, `API_URL` y `WEB_URL` son variables de repositorio y no de entorno.** El `if:` de un job
  se evalúa antes de que el job entre en su entorno; una variable del entorno `production` sería invisible ahí
  y el job quedaría siempre omitido. `monitoring.yml` no usa entorno y también las necesita.
- **Azure sin secreto de cliente (OIDC).** El registro de aplicación tiene credenciales federadas limitadas al
  entorno `production`, y su asignación de rol se limita al grupo `rg-quipu`. GitHub emite ahora el *subject*
  con los identificadores inmutables de propietario y repositorio
  (`repo:ForLess01@114840603/quipu@1498508375:environment:production`); fue necesario añadir una credencial
  federada con ese *subject* exacto. Sin ella, `azure/login` falla con `AADSTS700213` (ver §8).
- **Protección de `main`.** Se exigen los checks `backend-tests` y `frontend-and-offline-e2e`.

Secretos del operador fuera de GitHub (macOS Llavero, solo nombres): `quipu-prod-db-quipu_api` (contraseña del
rol `quipu_api`) y `quipu-prod-admin-key` (clave de `/admin`). Copias de trabajo: secretos `database-url` y
`admin-key` de la Container App.

### 5.7 Activación de la entrega automática

Con todo lo anterior en su lugar se fijó `DEPLOY_PRODUCTION=true`. La primera entrega automática
(`49847609673`) falló en `azure/login` por el *subject* OIDC; tras añadir la credencial federada se reejecutó y
terminó en verde.

---

## 6. Flujos de mantenimiento e integración continua

### 6.1 Flujo de entrega de un cambio

1. Trabajo en una rama; `git push` de la rama dispara `CI`.
2. Con CI verde en ese SHA, se hace *fast-forward* de `main` a ese commit (la protección exige los dos checks).
3. El push a `main` dispara de nuevo `CI` sobre el mismo SHA (por eso la evidencia muestra dos ejecuciones de CI
   por commit).
4. Al terminar `CI` en `main` con éxito, `workflow_run` dispara `Production delivery`.

```mermaid
sequenceDiagram
  participant Dev as Desarrollador
  participant GH as GitHub
  participant CI as CI
  participant CD as Production delivery
  participant R as GHCR
  participant AZ as Azure Container Apps
  participant VC as Vercel
  Dev->>GH: push rama
  GH->>CI: push
  CI-->>GH: backend-tests y frontend-and-offline-e2e en verde
  Dev->>GH: fast-forward de main
  GH->>CI: push a main
  CI-->>CD: workflow_run completed success
  CD->>CD: exige SHA actual de main y ambos checks verdes
  CD->>R: imagen linux/amd64 etiquetada con el SHA
  CD->>AZ: comprueba forma estable y actualiza por digest
  AZ-->>CD: nueva revisión lista
  CD->>VC: deploy --prebuilt --skip-domain
  CD->>VC: smoke del despliegue staged con cabecera bypass
  CD->>VC: promote
  CD->>CD: smoke de los dominios públicos
  alt falla una verificación
    CD->>VC: vercel rollback
    CD->>AZ: restaura la imagen anterior
  end
```

### 6.2 `CI` (`.github/workflows/ci.yml`)

Disparadores: `push` y `pull_request` en cualquier rama.

| Job | Pasos | Qué garantiza |
|---|---|---|
| `backend-tests` (ubuntu-24.04, servicio `postgres:16`) | `uv sync --frozen`; `ruff check`; paso `Apply the production schema to the disposable test database`; `pytest tests` con `QUIPU_TEST_POSTGRES_URL` | Estilo, el DDL real de producción y las 486 pruebas del backend, incluidas las de paridad PostgreSQL (`backend/tests/api/test_postgres.py`) |
| `frontend-and-offline-e2e` (ubuntu-24.04) | `tsc --noEmit`; `vitest run`; `pnpm build`; paso `Exercise rollout checks against the built PWA and offline API fixtures` (`test-smoke.sh`); Playwright con API simulada; Playwright con `playwright.real.config.ts` contra FastAPI real | Tipado, pruebas unitarias, build de producción, la lógica de `smoke.sh` y los escenarios offline E2E |

`test-smoke.sh` sustituye solo `curl` y comprueba que `smoke.sh` rechace: base de datos caída, latencia de
3,000 s, HTTP 503, release distinto entre API y PWA, y la ausencia de la cabecera de *bypass* cuando se espera.
También comprueba que esa cabecera nunca llegue al origen de la API.

### 6.3 `Production delivery` (`.github/workflows/cd.yml`)

Disparadores: `workflow_run` de `CI` en `main` (tipo `completed`) y `workflow_dispatch`. `concurrency` con
`cancel-in-progress: false` evita dos entregas simultáneas.

**Job `publish-image`** — corre si el CI terminó con éxito, fue un `push` del propio repositorio y
`DEPLOY_PRODUCTION == 'true'`; o por `workflow_dispatch` desde `main`.

1. `Require a current main commit with both CI checks green`: el SHA debe ser la punta actual de `main` y tener
   `backend-tests` y `frontend-and-offline-e2e` en `success`.
2. `Prepare the verified initial model for the image`: ejecuta `bootstrap_champion.py` (modo preparar) y sube
   el artefacto `initial-champion-<sha>`.
3. Construye y publica `ghcr.io/forless01/quipu-backend:<sha>` (`linux/amd64`) y expone su digest.

**Job `deploy`** — entorno `production`, permiso `id-token: write`; solo con `workflow_run` y
`DEPLOY_PRODUCTION == 'true'`. Un `workflow_dispatch` publica la imagen pero no despliega (así se generó el
artefacto del primer campeón en `49842749000`).

| Paso | Función |
|---|---|
| `Reject superseded commits and missing production settings` | Aborta si `main` avanzó o falta alguna variable; valida que `API_URL`/`WEB_URL` sean orígenes HTTPS |
| `Prepare a static PWA with same-origin API routing` | `pnpm build` con `VITE_QUIPU_ENV=prod` y `config.json` con el rewrite `/api/*` |
| `azure/login@v2` | Autenticación OIDC |
| `Require a stable API with production database credentials` | Verifica la forma de la Container App y guarda la imagen actual para reversión |
| `Update the provisioned API by immutable digest` | `az containerapp update --image <imagen>@<digest>`, verifica la imagen de la revisión nueva y espera hasta 300 s a que esté lista |
| `Stage the PWA and verify it before assigning production traffic` | `vercel deploy --prebuilt --prod --skip-domain`, `smoke.sh` contra la URL staged con la cabecera de *bypass*, y `vercel promote` |
| `Verify the public domains` | `smoke.sh` contra los dominios públicos |
| `Restore previous PWA if the public smoke check fails` | `vercel rollback` si la promoción ya ocurrió |
| `Restore previous API image on failure` | `az containerapp update --image <imagen anterior>` |

`smoke.sh` comprueba, con un límite de 3 s por petición y HTTP 200: `/api/health` (`status ok`, `db_ok true`,
release y catálogo no vacíos), `index.html` con enlace al manifiesto, `manifest.webmanifest` válido, y
`/api/manifest/latest` **a través de la PWA**, cuyo release y catálogo deben coincidir con los de la API. Esta
última comprobación detecta una PWA que apunte a otra versión del backend.

### 6.4 Entrenamiento continuo: `Demo challenger evaluation` (`.github/workflows/ct_retrain.yml`)

Disparadores: `schedule` semanal (`17 5 * * 1`, lunes 05:17 UTC) y `workflow_dispatch` con entrada
`batch_type` (`clean` o `poisoned`).

1. `Verify feature store and train in an isolated demo registry`: `build_feature_store.py` verifica el Feature
   Store y `train_candidate.py` entrena un *challenger* en un registro SQLite temporal del entorno `demo`.
2. `Verify the recorded verdict and unchanged champion`: `check-gate.sh` lee el **registro real** (no solo el
   informe) y exige: integridad 100 %, que el campeón activo no haya cambiado, que el veredicto registrado
   coincida con el del informe, `REJECT` para el lote envenenado y `WAIT` o `PROPOSE_PILOT` para el limpio.
3. Sube la evidencia como artefacto `demo-<batch>-<run_id>-<attempt>` (retención 14 días).

Este workflow **no toca producción**: los lotes simulados solo se admiten en `demo`
(`backend/app/services/ct.py` lanza `SimulatedBatchForbiddenError` en otro entorno y `POST /api/admin/ct/run`
responde 403). Un cambio de campeón en producción exige una acción auditada en `/api/admin/rollout`.

*Gate* champion–challenger (`backend/app/mlops/gate.py`; reglas en `docs/17_ESTRATEGIA_PRUEBAS_Y_CRITERIOS_FILTRO.md`, §3). Se aplica el primer filtro que corresponda:

| # | Filtro | Condición | Veredicto |
|---:|---|---|---|
| 1 | Integridad y evidencia | integridad < 100 % o evidencia incompleta | `BLOCK` |
| 2 | Cuarentena (Isolation Forest) | fracción contaminada > 0.25, ROC-AUC < 0.98, recall de ataques < 0.95 o FP humanos > 0.02 | `REJECT` |
| 3 | Tamaño muestral | N < 500 | `WAIT` |
| 4 | Peor cuartil temporal | delta < −2.0 pp | `REJECT` |
| 5 | Desperdicio de almacenamiento offline | delta > +1.0 pp | `REJECT` |
| 6 | Regresión global top-5 | delta < 0 | `REJECT` |
| 7 | Evidencia estadística | delta top-5 < +1.0 pp, IC95 inferior del *bootstrap* pareado ≤ 0 o McNemar p ≥ 0.05 | `WAIT` |
| 8 | Todo aprobado | — | `PROPOSE_PILOT` |

El máximo automático es `PROPOSE_PILOT`; `PROMOTE` solo se alcanza con una operación autorizada y auditada.
Umbral adicional de calidad del ranking: `SciFact NDCG@5 >= 0.55`
(`docs/16_METRICAS_EVALUACION_Y_VERSIONES_STACK.md`).

### 6.5 `Production monitoring` (`.github/workflows/monitoring.yml`)

Disparadores: `schedule` cada 6 horas (`23 */6 * * *`) y `workflow_dispatch`; solo si
`DEPLOY_PRODUCTION == 'true'`.

1. `Wake the scale-to-zero API`: hasta 3 reintentos con 60 s de margen contra `/api/health` (commit `44dbcc8`).
   Sin este paso, el arranque en frío (≈14,5 s) superaría siempre el presupuesto de 3 s.
2. `Check API, PWA and release consistency under three seconds`: ejecuta `smoke.sh` contra los dominios públicos.
3. Si falla, emite una anotación `::error::` en la ejecución.

Efecto secundario útil: cada ejecución hace `SELECT 1` en Supabase vía `/api/health`, lo que mantiene la base
activa frente a la pausa por 7 días de inactividad del plan gratuito.

---

## 7. Runbook

Variables usadas en los comandos:

```bash
APP=quipu-api; GROUP=rg-quipu; IMAGE=ghcr.io/forless01/quipu-backend
API_URL=https://quipu-api.ambitiousbay-38f6af96.eastus.azurecontainerapps.io
WEB_URL=https://quipu-rouge.vercel.app
```

### 7.1 Desplegar un cambio

Seguir §6.1. No hay despliegue manual de rutina: el despliegue es el resultado de un CI verde en `main`.
Comprobación posterior:

```bash
gh run list --repo ForLess01/quipu --workflow cd.yml --limit 3
API_URL=$API_URL WEB_URL=$WEB_URL bash .github/scripts/smoke.sh
```

### 7.2 Revertir la imagen de la API

`cd.yml` revierte solo si falla durante la entrega. Para revertir manualmente después:

```bash
az containerapp revision list -n $APP -g $GROUP -o table
az containerapp revision show -n $APP -g $GROUP --revision <revisión anterior> \
  --query 'properties.template.containers[0].image' -o tsv
az containerapp update -n $APP -g $GROUP --image "$IMAGE@sha256:<digest anterior>"
API_URL=$API_URL WEB_URL=$WEB_URL bash .github/scripts/smoke.sh
```

Revertir también el commit en `main` (con `git revert` y el flujo normal); si no, la próxima entrega volverá a
publicar la versión defectuosa.

### 7.3 Revertir la PWA

```bash
cd frontend
pnpm dlx vercel rollback --yes --token "$VERCEL_TOKEN"          # al despliegue de producción anterior
pnpm dlx vercel rollback <url-del-despliegue> --yes --token "$VERCEL_TOKEN"   # a uno concreto
```

Tras un *rollback*, Vercel deja de asignar automáticamente los dominios de producción a nuevos despliegues. La
siguiente entrega de `cd.yml` ejecuta `vercel promote` de forma explícita, lo que restablece la asignación.

### 7.4 Revertir el modelo (release activo)

Desde la consola `/admin` de la PWA, o con la API:

```bash
KEY=$(security find-generic-password -s quipu-prod-admin-key -w)   # ajustar -s/-a según cómo se guardó
curl -s -H "X-Admin-Key: $KEY" "$API_URL/api/admin/overview" | jq '.active_release.release_id, .rollback_target.release_id'
curl -s -X POST -H "X-Admin-Key: $KEY" -H 'Content-Type: application/json' "$API_URL/api/admin/rollback" \
  -d '{"target_release_id":"<release anterior>","expected_active_release":"<release activo>","reason":"<motivo>"}'
```

`expected_active_release` evita revertir sobre un estado que otro operador ya cambió (responde 409
`active_release_conflict`); un destino no elegible responde 409 `release_not_eligible`. Cada transición queda en
`admin_audit_log`. Hoy solo existe `bootstrap-route-v1`, por lo que todavía no hay destino de reversión.

### 7.5 Rotar secretos

| Secreto | Procedimiento |
|---|---|
| Clave de administración | Generar una nueva; actualizar la entrada `quipu-prod-admin-key` del Llavero; `az containerapp secret set -n $APP -g $GROUP --secrets admin-key=<nueva>`; reiniciar la revisión activa (`az containerapp revision restart -n $APP -g $GROUP --revision <activa>`), porque los secretos no se recargan en revisiones en ejecución; comprobar 401/403/200 en `/api/admin/overview`. |
| Contraseña de `quipu_api` | Calcular localmente un verificador SCRAM-SHA-256 nuevo; aplicar `ALTER ROLE quipu_api PASSWORD '<verificador>';` con `supabase db query --linked`; actualizar `quipu-prod-db-quipu_api` en el Llavero y el secreto `database-url` con el DSN nuevo; reiniciar la revisión; comprobar `db_ok: true`. Entre el `ALTER ROLE` y el reinicio la API no puede abrir conexiones nuevas: hacerlo en una ventana tranquila. |
| `VERCEL_TOKEN` | Crear un token nuevo en el panel de Vercel; `gh secret set VERCEL_TOKEN --env production --repo ForLess01/quipu`; revocar el anterior. |
| `VERCEL_AUTOMATION_BYPASS_SECRET` | Regenerar con la API de Vercel (`PATCH /v1/projects/{id}/protection-bypass`); `gh secret set VERCEL_AUTOMATION_BYPASS_SECRET --env production --repo ForLess01/quipu`. |
| Azure | No hay secreto que rotar (OIDC). Revisar periódicamente las credenciales federadas del registro de aplicación y su rol limitado a `rg-quipu`. |

Nunca pegar valores secretos en issues, commits, logs ni chats.

### 7.6 Exposición: `minReplicas: 1` y regreso a 0

```bash
# Antes de la exposición
az containerapp update -n $APP -g $GROUP --min-replicas 1
curl -s "$API_URL/api/health" | jq .        # confirmar réplica lista y db_ok true

# Al terminar
az containerapp update -n $APP -g $GROUP --min-replicas 0
az containerapp show -n $APP -g $GROUP --query 'properties.template.scale' -o json
```

Con una réplica permanente se consume la concesión gratuita de forma continua; volver a 0 el mismo día
(`docs/08_HARDWARE_CLIS_Y_ESTRATEGIA_DEPLOY.md`, §3).

### 7.7 Ejecutar flujos a demanda

```bash
gh workflow run ct_retrain.yml --repo ForLess01/quipu -f batch_type=clean
gh workflow run ct_retrain.yml --repo ForLess01/quipu -f batch_type=poisoned
gh workflow run monitoring.yml --repo ForLess01/quipu
```

---

## 8. Problemas conocidos y diagnóstico

| Síntoma | Causa | Acción |
|---|---|---|
| Primera petición tarda ≈15 s o el smoke falla por latencia | Escala a cero | Normal en frío. El monitoreo despierta la API antes de medir; para demostraciones usar §7.6. `docs/12_LIMITACIONES_Y_RESTRICCIONES.md` estimaba 1–3 s; la medición real es ≈14,5 s. |
| `azure/login` falla con `AADSTS700213` | El *subject* OIDC no coincide con ninguna credencial federada | Confirmar que existe la credencial con `repo:ForLess01@114840603/quipu@1498508375:environment:production`; el formato con nombres legibles ya no basta. |
| Jobs de `Production delivery` aparecen como `skipped` | `DEPLOY_PRODUCTION` no es `true`, el CI no fue un `push` exitoso o la variable se definió en el entorno en lugar del repositorio | Verificar `gh variable list --repo ForLess01/quipu`. |
| Smoke del despliegue staged devuelve 302 | Vercel Deployment Protection | `smoke.sh` envía `x-vercel-protection-bypass` solo al origen web (commit `ec4b39e`); revisar el secreto `VERCEL_AUTOMATION_BYPASS_SECRET`. |
| `Reject superseded commits...` falla | `main` avanzó mientras corría el CI | Esperado: la entrega del commit nuevo reemplaza a esta. |
| `Require a stable API...` falla | Alguien cambió la Container App (modo de revisiones, secreto de BD, revisión no lista) | Restaurar la configuración de §5.4. |
| La API arranca con `Verified TLS is required for non-loopback PostgreSQL connections` | DSN sin `sslmode=verify-full` | Corregir el secreto `database-url`. |
| Error de verificación de certificado contra el pooler | Falta `sslrootcert` o el archivo de la CA | Usar `/srv/certs/supabase-prod-ca-2021.crt`; si Supabase rota su CA, actualizar el archivo y la huella fijada en `test_dockerfile.py` en el mismo commit. |
| `/api/health` con `db_ok: false` y HTTP 503 | Base pausada, credenciales rotadas sin reinicio o límite de conexiones (15) agotado | Revisar el panel de Supabase; reiniciar la revisión tras rotar. |
| `vercel promote` deja de asignar dominios tras una reversión manual | Comportamiento de Instant Rollback | Ver §7.3. |
| CI falla en `Set up job` | Versión de acción no publicada | Ocurrió en `49824316504`; se corrigió en `8b10e02` usando una versión publicada de `astral-sh/setup-uv`. |

---

## 9. Evidencia de ejecución en GitHub Actions

Todas las ejecuciones son del 16/12/2026 en https://github.com/ForLess01/quipu/actions.

| Workflow | Ejecución | Commit | Resultado | Qué demuestra |
|---|---|---|---|---|
| CI | [49824316504](https://github.com/ForLess01/quipu/actions/runs/49824316504) | `8b55014` | failure | CI detiene un cambio defectuoso (acción no resoluble en `Set up job`) |
| CI | [49824525515](https://github.com/ForLess01/quipu/actions/runs/49824525515) | `8b10e02` | success | Corrección del caso anterior |
| CI | [49842233937](https://github.com/ForLess01/quipu/actions/runs/49842233937) | `918465d` | success | Ambos jobs verdes con la CA de Supabase fijada |
| Production delivery | [49842749000](https://github.com/ForLess01/quipu/actions/runs/49842749000) | `918465d` | success (`deploy` omitido) | `workflow_dispatch`: imagen y artefacto del primer campeón, sin despliegue |
| Production delivery | [49845212439](https://github.com/ForLess01/quipu/actions/runs/49845212439) | `ec4b39e` | skipped | Interruptor `DEPLOY_PRODUCTION` aún desactivado |
| Production delivery | [49847609673](https://github.com/ForLess01/quipu/actions/runs/49847609673) | `44dbcc8` | intento 1: failure en `azure/login`; intento 2: success | Primera entrega automática; diagnóstico y corrección del *subject* OIDC |
| Production monitoring | [49848925316](https://github.com/ForLess01/quipu/actions/runs/49848925316) | `44dbcc8` | success | Despertar de la API y smoke de 3 s |
| CI | [49849465551](https://github.com/ForLess01/quipu/actions/runs/49849465551), [49849870800](https://github.com/ForLess01/quipu/actions/runs/49849870800) | `00d31cd` | success | Doble CI por SHA: rama y luego `main` |
| Production delivery | [49850231996](https://github.com/ForLess01/quipu/actions/runs/49850231996) | `00d31cd` | success | Entrega completa: todos los pasos verdes, pasos de reversión omitidos |
| Demo challenger evaluation | [49853897443](https://github.com/ForLess01/quipu/actions/runs/49853897443) | `00d31cd` | success | Lote `clean`: veredicto `WAIT`, campeón `ct-champion-6568ffae` sin cambios |
| Demo challenger evaluation | [49853918849](https://github.com/ForLess01/quipu/actions/runs/49853918849) | `00d31cd` | success | Lote `poisoned`: veredicto `REJECT`, campeón `ct-champion-6568ffae` sin cambios |

**Nota sobre el entrenamiento continuo.** `Demo challenger evaluation` se ejecutó a demanda en GitHub el
16/12/2026 con ambos lotes de demostración. El lote limpio produjo `WAIT` (en la evidencia local registrada
en la bitácora: top-5 4854→4921, +0.89 pp, por debajo del +1.0 pp exigido) y el lote envenenado `REJECT`; en
ambos casos `check-gate.sh` confirmó que el campeón activo `ct-champion-6568ffae` no cambió. Las evidencias
(informe del *Feature Store*, reporte del candidato y registro SQLite aislado) quedan como artefactos de cada
ejecución durante 14 días. A partir de ahora el flujo también corre cada lunes a las 05:17 UTC.

---

## 10. Video de la exposición

`[URL del video: pendiente]`

Contenido previsto según la rúbrica: funcionamiento de la aplicación en inglés; dataset, entrenamiento,
hiperparámetros y métricas; despliegue; pipelines de mantenimiento e integración continua; y pruebas de esos
pipelines (por ejemplo, la ejecución de `Demo challenger evaluation` con `clean` y `poisoned`, y una entrega con
su smoke).

---

## 11. Limitaciones y pendientes operativos

- Entrenamiento continuo de producción con telemetría real: el pipeline actual evalúa *challengers* en `demo`
  con lotes simulados; la promoción en `prod` es manual y auditada.
- Prueba en teléfono físico (QR, modo avión, reapertura en frío y `/admin`): pendiente.
- Las alertas del monitoreo son anotaciones en la ejecución; no hay notificación externa configurada.
- Plan gratuito de Supabase: 500 MB y pausa por inactividad; el monitoreo cada 6 h mitiga la pausa.
- `CONNECTION LIMIT 15` del rol `quipu_api`, suficiente para `maxReplicas: 1`; revisarlo si se aumentan las
  réplicas.
