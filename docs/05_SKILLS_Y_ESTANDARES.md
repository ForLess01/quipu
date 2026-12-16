# 05 — Inventario de Skills Especializadas y Estándares de Ingeniería

**Para implementar Quipu, cargar primero las skills asociadas al cambio en [AGENTS.md](../AGENTS.md).** Este inventario distingue el conjunto mínimo instalado de las referencias consultadas. El frontend usa exclusivamente `pnpm` y el backend, `uv`; las versiones y los lockfiles se rigen por [docs/16](16_METRICAS_EVALUACION_Y_VERSIONES_STACK.md).

---

## 1. Skills complementarias por fase

| Skill | Fase de Quipu | Qué aporta concretamente |
|---|---|---|
| `ui-styling` / `frontend-design` / `impeccable` | Interfaz PWA en inglés | Diseño profesional, jerarquía visual limpia, accesibilidad, estados vacíos/offline/error sin estética genérica |
| `ux-baseline-check` + `ui-polish-pass` | Revisión UI final | Auditoría obligatoria de estados (cargando, offline, sin resultados, error de cuota) antes de presentar |
| `a11y-debugging` + `web-perf` | Auditoría PWA | Navegación por teclado, foco en modales, contraste WCAG y mediciones de rendimiento |
| `security-audit` | Seguridad & Privacidad | Revisión de endpoints `/admin/*`, validación de entradas, manejo de secretos y protección contra inyección |
| `cognitive-doc-design` | Informe TI y Docs | Documentación escaneable y orientada a baja carga cognitiva para el informe de 8 puntos |
| `work-unit-commits` | Git y CI/CD | Commits convencionales atómicos que mantienen código, tests y documentación sincronizados |
| `literature-search-arxiv` / `literature-search-openalex` | Investigación bibliográfica | Patrones de consulta, paginación y respeto de límites; no determinan qué conectores se habilitan en Quipu |
| `ml-best-practices` | Pipeline ML | Estándares de reproducibilidad, prevención de *data leakage* y validación de modelos |

---

## 2. Referencias históricas del catálogo de skills

La consulta de `skills.sh` del 15 de diciembre de 2026 consideró el origen y la adopción. Las cifras son una instantánea del catálogo, no un requisito de instalación ni una prueba de calidad.

| Categoría | Skill evaluada (`owner/repo@skill`) | Instalaciones registradas |
|---|---|---:|
| Pruebas web | `microsoft/playwright-cli@playwright-cli` | 244.5K |
| Pruebas web | `anthropics/skills@webapp-testing` | 234.3K |
| Especificación de workflows | `github/awesome-copilot@create-github-action-workflow-specification` | 11.1K |
| Aprendizaje automático | `k-dense-ai/scientific-agent-skills@scikit-learn` | 2.7K |
| Aprendizaje por refuerzo | `k-dense-ai/scientific-agent-skills@stable-baselines3` | 2.4K |

---

## 3. Constancia de filtro de calidad (skills descartadas o con cautela)

La búsqueda histórica de skills MLOps registró menos de 500 instalaciones por resultado (`mlops-engineer`: 479, `mlops-workflows`: 452, `ai-mlops`: 200). No se adoptaron como fuente normativa: el [flujo de trabajo de Quipu](02_PERFIL_CRITERIOS_Y_FLUJO_MLOPS.md) remite a la bibliografía del sílabo y a las *Google Rules of Machine Learning*. La skill `cloudflare` correspondía a una alternativa histórica de frontend; no se requiere para el despliegue vigente.

### Conjunto mínimo registrado como instalado (15 de diciembre de 2026)
- [x] `fastapi/fastapi@fastapi` (`~/.agents/skills/fastapi/SKILL.md`) — backend limpio y asíncrono
- [x] `supabase/agent-skills@supabase-postgres-best-practices` (`~/.agents/skills/supabase-postgres-best-practices/SKILL.md`) — esquema SQL e índices óptimos
- [x] `github/awesome-copilot@multi-stage-dockerfile` (`~/.agents/skills/multi-stage-dockerfile/SKILL.md`) — imagen `linux/amd64` para Azure Container Apps, publicada en GHCR
- [x] `currents-dev/playwright-best-practices-skill@playwright-best-practices` (`~/.agents/skills/playwright-best-practices/SKILL.md`) — test E2E real con `setOffline(true)`
- [x] `alinaqi/maggy@pwa-development` (`~/.agents/skills/pwa-development/SKILL.md`) — Service Worker + IndexedDB + manejo de cuotas
- [x] `nextlevelbuilder/ui-ux-pro-max-skill@ui-ux-pro-max` (`~/.agents/skills/ui-ux-pro-max/SKILL.md`, 514.7K instalaciones) — diseño UX/UI avanzado
- [x] `emilkowalski/skills@mobile-native` (`~/.agents/skills/mobile-native/SKILL.md`, 201.3K instalaciones) — usabilidad nativa móvil y ergonomía PWA
- [x] `callstackincubator/agent-skills@github-actions` (`~/.agents/skills/github-actions/SKILL.md`, 14.4K instalaciones) + locales `branch-pr` y `work-unit-commits` — flujo GitHub, PRs y workflows CI/CD/CT *(nota: `github/awesome-copilot` falló por timeout de clonado del monorepo)*
- [x] **Skill propia del proyecto creada y registrada en `AGENTS.md`:** `skills/quipu-role-ux/SKILL.md` — contrato LLM-first de **Progressive Disclosure por rol** (Student sin jerga ML vs Evaluator `AI Inspector` vs Academic Editor vs IT MLOps `/admin`).
