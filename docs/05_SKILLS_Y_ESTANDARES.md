# 05 — Inventario de Skills Especializadas y Estándares de Ingeniería

> **Propósito:** Mapear qué *agent skills* ya están instaladas en el entorno local y cuáles existen en el ecosistema abierto (`skills.sh`, verificadas vía `npx skills find` el 15-Dic-2026) para ejecutar cada fase de OFFGRID con estándares de producción, filtrando por calidad (instalaciones y reputación de origen).

---

## 1. Skills YA instaladas localmente aplicables a OFFGRID

| Skill local | Fase de OFFGRID | Qué aporta concretamente |
|---|---|---|
| `cloudflare` | Despliegue Frontend | Mejores prácticas oficiales para Cloudflare Pages, cachés, headers y configuración sin errores |
| `ui-styling` / `frontend-design` / `impeccable` | Interfaz PWA en inglés | Diseño profesional, jerarquía visual limpia, accesibilidad, estados vacíos/offline/error sin estética genérica |
| `ux-baseline-check` + `ui-polish-pass` | Revisión UI final | Auditoría obligatoria de estados (cargando, offline, sin resultados, error de cuota) antes de presentar |
| `a11y-debugging` + `web-perf` | Auditoría PWA | Navegación por teclado, foco en modales, contraste WCAG y Core Web Vitals |
| `security-audit` | Seguridad & Privacidad | Revisión de endpoints `/admin/*`, validación de entradas, manejo de secretos y protección contra inyección |
| `cognitive-doc-design` | Informe TI y Docs | Documentación escaneable y orientada a baja carga cognitiva para el informe de 8 puntos |
| `work-unit-commits` | Git y CI/CD | Commits convencionales atómicos que mantienen código, tests y documentación sincronizados |
| `literature-search-arxiv` / `literature-search-openalex` | Conectores académicos | Patrones probados de consulta, paginación y respeto de rate limits en APIs científicas |
| `ml-best-practices` | Pipeline ML | Estándares de reproducibilidad, prevención de *data leakage* y validación de modelos |

---

## 2. Skills verificadas en `skills.sh` recomendadas para instalar (Alta confianza)

Todas verificadas mediante `npx skills find` aplicando el filtro de calidad (`>= 1K installs` y/o repositorios oficiales):

| Categoría | Skill (`owner/repo@skill`) | Instalaciones | Origen / Confianza | Comando de instalación |
|---|---|---:|---|---|
| **Base de datos (Supabase/Postgres)** | `supabase/agent-skills@supabase-postgres-best-practices` | **521.4K** | Oficial Supabase | `npx skills add supabase/agent-skills@supabase-postgres-best-practices -g -y` |
| **Testing E2E Offline (Playwright)** | `microsoft/playwright-cli@playwright-cli` | **244.5K** | Oficial Microsoft | `npx skills add microsoft/playwright-cli@playwright-cli -g -y` |
| **Testing Web App** | `anthropics/skills@webapp-testing` | **234.3K** | Oficial Anthropic | `npx skills add anthropics/skills@webapp-testing -g -y` |
| **UX Móvil / PWA Native Feel** | `emilkowalski/skills@mobile-native` | **201.3K** | Alta reputación UI | `npx skills add emilkowalski/skills@mobile-native -g -y` |
| **Playwright Best Practices** | `currents-dev/playwright-best-practices-skill@playwright-best-practices` | **121.0K** | Especialista QA | `npx skills add currents-dev/playwright-best-practices-skill@playwright-best-practices -g -y` |
| **Docker Multi-Stage (Render 512 MB)** | `github/awesome-copilot@multi-stage-dockerfile` | **32.5K** | Oficial GitHub | `npx skills add github/awesome-copilot@multi-stage-dockerfile -g -y` |
| **Backend FastAPI** | `fastapi/fastapi@fastapi` | **18.3K** | Oficial FastAPI | `npx skills add fastapi/fastapi@fastapi -g -y` |
| **GitHub Actions CI/CD/CT** | `github/awesome-copilot@create-github-action-workflow-specification` | **11.1K** | Oficial GitHub | `npx skills add github/awesome-copilot@create-github-action-workflow-specification -g -y` |
| **PWA Offline-First** | `alinaqi/maggy@pwa-development` | **5.2K** | Comunidad validada | `npx skills add alinaqi/maggy@pwa-development -g -y` |
| **Machine Learning (Scikit-learn)** | `k-dense-ai/scientific-agent-skills@scikit-learn` | **2.7K** | Comunidad científica | `npx skills add k-dense-ai/scientific-agent-skills@scikit-learn -g -y` |
| **Reinforcement Learning** | `k-dense-ai/scientific-agent-skills@stable-baselines3` | **2.4K** | Comunidad científica | `npx skills add k-dense-ai/scientific-agent-skills@stable-baselines3 -g -y` |

---

## 3. Constancia de filtro de calidad (skills descartadas o con cautela)

Durante la búsqueda `npx skills find mlops`, los resultados disponibles en el registro abierto presentaron menos de 500 instalaciones (`mlops-engineer`: 479, `mlops-workflows`: 452, `ai-mlops`: 200). Siguiendo el criterio de verificación de calidad (`find-skills`), **no se recomiendan como fuente autoritativa**; en su lugar, los estándares MLOps del proyecto se basan directamente en la bibliografía oficial del sílabo (**Chip Huyen, *Designing Machine Learning Systems***), las *Google Rules of Machine Learning* y el protocolo verificado en `docs/02_PERFIL_CRITERIOS_Y_FLUJO_MLOPS.md`.

### Pack mínimo instalado y verificado (15-Dic-2026)
- [x] `fastapi/fastapi@fastapi` (`~/.agents/skills/fastapi/SKILL.md`) — backend limpio y asíncrono
- [x] `supabase/agent-skills@supabase-postgres-best-practices` (`~/.agents/skills/supabase-postgres-best-practices/SKILL.md`) — esquema SQL e índices óptimos
- [x] `github/awesome-copilot@multi-stage-dockerfile` (`~/.agents/skills/multi-stage-dockerfile/SKILL.md`) — imagen Docker liviana para contenedor en la nube
- [x] `currents-dev/playwright-best-practices-skill@playwright-best-practices` (`~/.agents/skills/playwright-best-practices/SKILL.md`) — test E2E real con `setOffline(true)`
- [x] `alinaqi/maggy@pwa-development` (`~/.agents/skills/pwa-development/SKILL.md`) — Service Worker + IndexedDB + manejo de cuotas
- [x] `nextlevelbuilder/ui-ux-pro-max-skill@ui-ux-pro-max` (`~/.agents/skills/ui-ux-pro-max/SKILL.md`, 514.7K instalaciones) — diseño UX/UI avanzado
- [x] `emilkowalski/skills@mobile-native` (`~/.agents/skills/mobile-native/SKILL.md`, 201.3K instalaciones) — usabilidad nativa móvil y ergonomía PWA
- [x] **Skill propia del proyecto creada y registrada en `AGENTS.md`:** `skills/quipu-role-ux/SKILL.md` — contrato LLM-first de **Progressive Disclosure por rol** (Student sin jerga ML vs Evaluator `AI Inspector` vs Academic Editor vs IT MLOps `/admin`).
