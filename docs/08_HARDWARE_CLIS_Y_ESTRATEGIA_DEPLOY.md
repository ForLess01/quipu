# 08 — Entorno local y estrategia de despliegue de Quipu

**Despliegue aprobado:** PWA estática en **Vercel**, API FastAPI/ML en **Azure Container Apps** (`Azure for Students`), imagen `linux/amd64` en **GHCR** y PostgreSQL en **Supabase** (`sa-east-1`, São Paulo). La automatización prevista usa GitHub Actions. El repositorio y el inventario local no acreditan que la aplicación, los workflows ni el despliegue estén operativos.

---

## 1. Hardware local registrado (15 de diciembre de 2026)

| Recurso | Inventario local | Implicación para Quipu |
|---|---|---|
| **Arquitectura / chip** | **Apple M5 Pro (`arm64`)** | La arquitectura local difiere del objetivo de la imagen de producción |
| **CPU** | **15 núcleos** | Capacidad local para tareas paralelas; no representa la CPU del contenedor |
| **Memoria RAM** | **24 GB unificada** | Usar el [presupuesto de memoria del backend](15_ARQUITECTURA_MODELO_ML_MLOPS.md) para dimensionar y luego medir el contenedor |
| **Disco libre en `/`** | **125 GB libres** (de 926 GB) | Instantánea local; comprobar espacio antes de descargar dependencias o datasets |

El workflow de entrega debe construir para `linux/amd64` y publicar la imagen en GHCR; no reutilizar una imagen local `arm64` como artefacto de producción.

---

## 2. Runtimes y CLIs del stack aprobado

Inventario de la auditoría del 15 de diciembre de 2026; no confirma que las sesiones, cuotas ni recursos sigan disponibles.

| Herramienta | Estado registrado | Versión local | Sesión / estado en la auditoría | Uso previsto en Quipu |
|---|---|---|---|---|
| **`gh` (GitHub CLI)** | Instalado | `2.106.1` | Sesión autenticada | Inspeccionar los workflows de GitHub Actions una vez implementados |
| **`az` (Azure CLI)** | Instalado | `2.89.1` | Suscripción `Azure for Students` habilitada | Administrar el backend de Azure Container Apps |
| **`vercel`** | Instalado | `63.1.0` | Sesión autenticada | Desplegar la PWA estática por HTTPS |
| **`supabase`** | Instalado | `2.109.1` | Sesión autenticada; se registró un cupo libre | Provisionar PostgreSQL en `sa-east-1` y aplicar el esquema |
| **`docker`** | Instalado | `29.5.3` | Daemon detenido | Validar localmente la imagen; GitHub Actions construirá la de entrega |
| **`node` / `pnpm`** | Instalados | `24.14.1` / `11.9.0` | Operativos | Usar solo `pnpm` para dependencias y comandos del frontend |
| **Python / `uv`** | Instalados | `3.11.7` / `0.11.21` | Operativos | Usar solo `uv` para dependencias y comandos del backend y de ML |

---

## 3. Flujo previsto de despliegue

```mermaid
flowchart LR
    GHA["GitHub Actions"] -->|Publica la PWA estática| VER["Vercel · HTTPS"]
    GHA -->|Publica imagen linux/amd64| GHCR["GHCR"]
    GHCR -->|Imagen del backend| ACA["Azure Container Apps · FastAPI y ML"]
    USER["PWA en el dispositivo · IndexedDB y Service Worker"] -->|Carga la interfaz| VER
    USER -->|API REST por HTTPS| ACA
    ACA <-->|Conexión TLS| SUPA["Supabase PostgreSQL · sa-east-1"]
```

### Verificación y control de costos

1. Confirmar el cupo de Supabase y los límites de los planes antes de aprovisionar. El costo directo de **$0 es una meta condicionada al consumo**, no un resultado medido; consultar [docs/16](16_METRICAS_EVALUACION_Y_VERSIONES_STACK.md) para las cuotas vigentes.
2. Configurar Azure Container Apps en Consumption con `minReplicas: 0` por defecto. Durante la ventana de exposición, prever `minReplicas: 1` y comprobar que la réplica esté lista; al terminar, volver a `minReplicas: 0`. Esto reduce el riesgo de arranque en frío, no garantiza una latencia determinada.
3. Tras el despliegue, verificar el QR y la URL HTTPS de Vercel, la revisión de Azure y `db_ok` en `/api/health`; medir latencia y memoria y registrar el consumo real. No usar la dimensión local ni las estimaciones de diseño como resultados de producción.

## 4. Alternativas históricas (no forman parte del despliegue)

Se consideraron Azure Static Web Apps, Cloudflare Pages y GitHub Pages para el frontend; Render y Google Cloud Run para el backend; Neon, Render Postgres y Azure Database for PostgreSQL para persistencia; y Azure Container Registry y Docker Hub para imágenes. No son instrucciones de despliegue ni contingencias aprobadas.
