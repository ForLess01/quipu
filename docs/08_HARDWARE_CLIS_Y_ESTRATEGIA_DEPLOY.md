# 08 — Auditoría de Hardware Local, CLIs Instalados y Estrategia Óptima de Despliegue

> **Decisión principal de infraestructura:** Aprovechar lo que **ya está instalado y autenticado hoy** para lograr calidad de producción a costo **$0** sin *cold starts* críticos durante la exposición: **Vercel** (o Azure Static Web Apps) para la PWA HTTPS + **Azure Container Apps (`Azure for Students`)** para el backend FastAPI/ML + **Supabase PostgreSQL (`sa-east-1` São Paulo)** + **GitHub Actions**.

---

## 1. Auditoría real de hardware local (verificada el 15-Dic-2026)

| Recurso | Especificación medida | Impacto en el desarrollo de OFFGRID |
|---|---|---|
| **Arquitectura / Chip** | **Apple M5 Pro (`arm64`)** | Compilación de Vite, pruebas Pytest, Playwright y entrenamiento ML/RL en segundos |
| **Núcleos CPU** | **15 cores** | Permite paralelizar cosecha de datasets, bootstrap de 2,000 remuestreos (~5 s) y suites de tests sin cuello de botella |
| **Memoria RAM** | **24 GB unificada** | Sobra para desarrollo local; **precaución arquitectónica:** nunca asumir 24 GB en la nube (dimensionar el contenedor backend para **≤ 512 MB – 1 GB RAM**) |
| **Disco libre en `/`** | **125 GB libres** (de 926 GB) | Espacio holgado para cachés de `uv`, `pnpm`, navegadores Playwright y snapshots Parquet |

> [!WARNING]
> **Regla de arquitectura ARM64 → AMD64:** Tu Mac es `arm64` (Apple Silicon), mientras que Azure Container Apps, Render y GitHub Actions corren en `linux/amd64`. Al construir imágenes Docker para nube se debe usar `--platform linux/amd64` o construir directamente en **GitHub Actions / Azure Container Registry (`az acr build`)** para evitar errores `exec format error` en producción.

---

## 2. Inventario verificado de runtimes y CLIs de despliegue

Verificado directamente en tu entorno sin exponer credenciales ni tokens:

| Herramienta | Estado | Versión | Sesión / Estado operativo | Uso asignado en OFFGRID |
|---|---|---|---|---|
| **`gh` (GitHub CLI)** | Instalado | `2.106.1` | **Autenticado (`ForLess01`, SSH activo)** | Crear repo, disparar/inspeccionar GitHub Actions (`CI/CD/CT/Monitoring`) |
| **`az` (Azure CLI)** | Instalado | `2.89.1` | **Autenticado (`Azure for Students`, `Enabled`)** | Desplegar **Azure Container Apps** (Backend FastAPI) y/o **Azure Static Web Apps** |
| **`vercel`** | Instalado | `63.1.0` | **Autenticado (`forless01`)** | Despliegue inmediato de la **Frontend PWA HTTPS** con CDN global y 0 ms de cold start |
| **`supabase`** | Instalado | `2.109.1` | **Autenticado** (1 proyecto activo en `sa-east-1`, **1 cupo gratuito libre**) | Base de datos **PostgreSQL 17 en `sa-east-1` (São Paulo)** — menor latencia hacia Perú |
| **`gcloud`** | Instalado | `578.0.0` | **Autenticado** | Respaldo viable (Google Cloud Run) si se requiere alternativa a Azure |
| **`render`** | Instalado | `2.21.0` | No autenticado (`unauthorized`) | Respaldo secundario (solo si se inicia sesión) |
| **`docker`** | Instalado | `29.5.3` | **Daemon detenido actualmente** | Arrancar solo para prueba local; en producción construir en remoto vía `az acr build` o GitHub Actions |
| **`node` / `pnpm` / `npm`** | Instalados | `24.14.1` / `11.9.0` / `11.11.0` | Operativos | Frontend React/Vite PWA + scripts de validación |
| **`python3` / `uv`** | Instalados | `3.11.7` / `0.11.21` | Operativos | Backend FastAPI + Scikit-learn + pipelines ML/MLOps |
| `wrangler`, `flyctl`, `railway`, `playwright` | No instalados globalmente | — | `playwright` se instala como `devDependency` del frontend | No depender de CLIs ausentes para el despliegue principal |

---

## 3. Comparativa de plataformas de despliegue (Gratis vs Azure)

| Capa | Opción A (Recomendada — **Ya autenticada hoy**) | Opción B (100% Free sin crédito) | Por qué gana la Opción A |
|---|---|---|---|
| **Frontend PWA (HTTPS)** | **Vercel** (`forless01`) o **Azure Static Web Apps Free** | Cloudflare Pages / GitHub Pages | Vercel ya está logueado, despliega en <30 s con previews automáticos por PR, HTTPS nativo para Service Workers y 0 cold start |
| **Backend API + ML** | **Azure Container Apps (Consumption Plan)** con `Azure for Students` | Render Free Tier | **Render Free** tiene 512 MB RAM y **30–60 s de cold start** tras 15 min inactivo. **Azure Container Apps** incluye grant mensual siempre gratuito (**180,000 vCPU-s + 360,000 GiB-s + 2M reqs**), 1–2 s de arranque, hasta 1–2 GB RAM, y permite activar `minReplicas=1` durante la exposición (0 s de cold start usando centavos del crédito estudiantil) |
| **Base de Datos** | **Supabase PostgreSQL Free (`sa-east-1` São Paulo)** | Neon / Render Postgres | Ya autenticado, 500 MB gratis, **no expira a los 30 días** (Render sí borra DB free a los 30 días), y Azure no tiene PostgreSQL *Always Free* permanente |
| **Registry / Contenedores** | **GitHub Container Registry (`ghcr.io`)** gratis para repos públicos o **Azure ACR** | Docker Hub | Integración directa con GitHub Actions sin necesidad de levantar el daemon Docker local en Mac |

---

## 4. Arquitectura de despliegue recomendada y control de costos ($0)

```mermaid
flowchart LR
    DEV["Mac M5 Pro\n(gh + vercel + az + supabase)"] -->|git push / PR| GHA["GitHub Actions\nCI + Playwright Offline + CT"]
    GHA -->|Deploy PWA| VER["Vercel / Azure SWA\nHTTPS CDN Global (0 cold start)"]
    GHA -->|Build linux/amd64 -> ghcr.io| ACA["Azure Container Apps\nFastAPI + ML Engine\n(Consumption Free Grant)"]
    ACA <-->|Pool TLS| SUPA["Supabase PostgreSQL 17\nsa-east-1 (São Paulo)"]
    VER <-->|REST /api/*| ACA
    USER["Celular Docente (QR)\nPWA + IndexedDB + SW"] <--> VER
```

### Checklist de higiene de costos en Azure for Students
1. Usar **Azure Container Apps** en plan **Consumption** (escala a 0 automáticamente tras la exposición → costo $0 dentro del grant mensual gratuito).
2. Durante la ventana de exposición (2 horas), fijar `minReplicas: 1` (0.5 vCPU, 1 GiB RAM) para garantizar **latencia instantánea sin cold start**; al terminar la exposición, devolver `minReplicas: 0` en un comando `az containerapp update`.
3. **No crear** Azure Database for PostgreSQL Flexible Server (cuesta por hora); usar el cupo gratuito libre de **Supabase `sa-east-1`**.
4. Usar **GitHub Container Registry (`ghcr.io`)** en lugar de Azure Container Registry pago (ahorra ~$5/mes del registro).
