# QUIPU_MASTER_GUIDE — Guía Maestra de Navegación y Gobierno Documental

> **Qué es este archivo:** El **enrutador central** del proyecto **Quipu** (*Predictive Offline Knowledge Engine*, SIS320 Unidad 2, UNA Puno). **No duplica** el contenido de los documentos técnicos: únicamente te indica **dónde consultar cada tema**, **cómo mantener actualizada cada pieza** y **qué reglas obligatorias rigen cualquier modificación**.

---

## 1. Regla de Oro sobre Edición de Documentos (OBLIGATORIA)

> [!CAUTION]
> **Aviso obligatorio al usuario antes de editar documentos normativos.**
> Ningún agente ni colaborador debe modificar silenciosamente los documentos de especificación, arquitectura, contratos o reglas (`QUIPU_MASTER_GUIDE.md`, `AGENTS.md`, `OFFGRID_MASTER_PLAN.md`, `OFFGRID_MVP_v2.md`, `docs/01_*` a `docs/17_*`, `docs/datasets/*`, `docs/articulos/*`, `skills/*`).
> **Si se detecta la necesidad de actualizar alguno de estos archivos:**
> 1. **Informar primero al usuario** indicando archivo exacto, qué cambiaría y por qué (evidencia técnica o requisito nuevo).
> 2. **Esperar confirmación explícita** antes de aplicar la edición.
> 3. **Excepción operativa:** las bitácoras vivas (`HANDOFF.md` y `docs/04_BITACORA_INVESTIGACION.md`) sí se actualizan al cerrar cada unidad de trabajo, reportando siempre al usuario qué se registró.

**Precedencia.** Las indicaciones y el sílabo fijan los entregables; `AGENTS.md` y esta guía rigen el trabajo. Para implementar, consultar `06` (contratos), `11` y `13` (producto y roles), `12` (límites), `14` y `15` (arquitectura), `16` (métricas) y `17` (pruebas y veredictos). Los planes OFFGRID, los experimentos y las bitácoras explican la evolución. No sustituyen un contrato vigente ni acreditan que algo esté desplegado. Ante una discrepancia, conservar la restricción más exigente y resolverla en su documento fuente antes de implementar.

---

## 2. Reglas Duras de Toolchain, Git y Entorno

| Regla | Obligatorio (USAR) | Prohibido (NUNCA USAR) |
|---|---|---|
| **Gestor Frontend (JS/TS)** | **`pnpm`** (`pnpm install`, `pnpm add`, `pnpm dev`, `pnpm build`, `pnpm exec`, `pnpm-lock.yaml`) | **`npm`**, `npx` innecesario, `yarn`, `package-lock.json`, `yarn.lock` |
| **Gestor Backend (Python)** | **`uv`** (`uv sync`, `uv add`, `uv run pytest`, `uv run ruff`, `uv.lock`) | `pip` directo, `python` global sin entorno `uv` |
| **Artefactos locales de agentes** | Mantener localmente (`.atl/`, `.engram/`, `.sdd/`, `graphify-out/`, `.env*`) | **NUNCA** hacer `git add`, `commit` ni `push` al repo remoto |
| **Modificación de código** | Leer archivo + verificar contratos + correr tests antes y después | Editar a ciegas sin verificar impacto |
| **Historial Git** | Conventional commits claros sin atribución IA, **solo tras confirmación del usuario** | `git commit` / `git push` sin autorización, `Co-Authored-By`, `--force` |

---

## 3. Mapa de Consulta Rápida ("Si buscas X → consulta Y")

### A. Continuidad, Reglas y Contexto del Curso
| Si necesitas saber... | Consulta este archivo |
|---|---|
| En qué fase exacta estamos, último commit y próximo paso (relevo entre agentes) | [HANDOFF.md](HANDOFF.md) |
| Reglas obligatorias para agentes IA y skills activas del repositorio | [AGENTS.md](AGENTS.md) |
| Requisitos oficiales de la docente, fechas y rúbrica exacta (20/20 pts) | [docs/01_REQUISITOS_Y_RUBRICA.md](docs/01_REQUISITOS_Y_RUBRICA.md) |
| Enunciado original del curso y sílabo completo SIS320 | [Indicaciones.md](Indicaciones%20y%20Contenido%20del%20Curso/Indicaciones.md) · [Silabo_SIS320_y_Contenido_Unidad_2.md](Indicaciones%20y%20Contenido%20del%20Curso/Silabo_SIS320_y_Contenido_Unidad_2.md) |
| Bitácora cronológica de investigación, verificaciones y bloqueos | [docs/04_BITACORA_INVESTIGACION.md](docs/04_BITACORA_INVESTIGACION.md) |
| Resumen histórico del plan de evolución (v2 → Quipu v3) | [OFFGRID_MASTER_PLAN.md](OFFGRID_MASTER_PLAN.md) · [OFFGRID_MVP_v2.md](OFFGRID_MVP_v2.md) |

### B. Producto, UI/UX, Marca y Gráficas
| Si necesitas saber... | Consulta este archivo |
|---|---|
| Qué debe hacer el producto profesional (PRD de los 5 módulos y criterios de aceptación) | [docs/11_PRODUCTO_ESPERADO_PRD.md](docs/11_PRODUCTO_ESPERADO_PRD.md) |
| Qué ve cada tipo de usuario (Student, `AI Inspector`, Editor, IT Admin), Design Tokens Quipu #10 y wireframes | [docs/13_ARQUITECTURA_UI_UX.md](docs/13_ARQUITECTURA_UI_UX.md) |
| Reglas ejecutables LLM-first de UI por rol (cargar antes de codificar frontend) | [skills/quipu-role-ux/SKILL.md](skills/quipu-role-ux/SKILL.md) |
| Estándares responsive (`375px`–`1800px`), accesibilidad, estados UX y las 8 gráficas Recharts/SVG | [docs/09_DESARROLLO_WEB_MOVIL_RESPONSIVE_Y_GRAFICAS.md](docs/09_DESARROLLO_WEB_MOVIL_RESPONSIVE_Y_GRAFICAS.md) |
| Logotipos SVG definitivos e íconos PNG PWA (Propuesta 10) | `assets/brand/` (`quipu-icon-dark.svg`, `quipu-mark-light.svg`, `quipu-mark-dark.svg`, `icon-512.png`, `icon-192.png`, `apple-touch-icon.png`, `favicon-32.png`) |

### C. Arquitectura del Sistema, Contratos, Infraestructura y Seguridad
| Si necesitas saber... | Consulta este archivo |
|---|---|
| Arquitectura C4 (Contexto, Contenedores, Clean Architecture, resiliencia anti-`429`, seguridad) | [docs/14_ARQUITECTURA_SISTEMA_APP.md](docs/14_ARQUITECTURA_SISTEMA_APP.md) |
| Esquema SQL PostgreSQL/Supabase, endpoints FastAPI, IndexedDB + SHA-256 y 4 workflows YAML | [docs/06_CONTRATOS_API_Y_BASE_DE_DATOS.md](docs/06_CONTRATOS_API_Y_BASE_DE_DATOS.md) |
| Auditoría de tu Mac M5 Pro, CLIs autenticados (`gh`, `az`, `vercel`, `supabase`) y arquitectura $0 en nube | [docs/08_HARDWARE_CLIS_Y_ESTRATEGIA_DEPLOY.md](docs/08_HARDWARE_CLIS_Y_ESTRATEGIA_DEPLOY.md) |
| Cuotas de Vercel, Azure Container Apps, Supabase, GitHub Actions/GHCR y versiones de referencia (versiones efectivas en los lockfiles) | [docs/16_METRICAS_EVALUACION_Y_VERSIONES_STACK.md](docs/16_METRICAS_EVALUACION_Y_VERSIONES_STACK.md) |
| Limitaciones explícitas, rate limits de las 7 APIs externas y exclusiones de v1.0 | [docs/12_LIMITACIONES_Y_RESTRICCIONES.md](docs/12_LIMITACIONES_Y_RESTRICCIONES.md) |

### D. Machine Learning, RL, MLOps y Defensa ante el Jurado
| Si necesitas saber... | Consulta este archivo |
|---|---|
| Arquitectura de inferencia y CT, artefactos de Registry y estimaciones de latencia y memoria | [docs/15_ARQUITECTURA_MODELO_ML_MLOPS.md](docs/15_ARQUITECTURA_MODELO_ML_MLOPS.md) |
| Scorecard oficial de métricas ML y umbrales bloqueantes de CI/CT | [docs/16_METRICAS_EVALUACION_Y_VERSIONES_STACK.md](docs/16_METRICAS_EVALUACION_Y_VERSIONES_STACK.md) |
| **Estrategia integral de pruebas (7 capas) y criterios exactos de calificación/filtro** | [docs/17_ESTRATEGIA_PRUEBAS_Y_CRITERIOS_FILTRO.md](docs/17_ESTRATEGIA_PRUEBAS_Y_CRITERIOS_FILTRO.md) |
| Curvas de tuning, IC 95% Bootstrap Pareado (2,000), benchmark multi-dominio y compresión arXiv HTML (81.1%) | [docs/07_ARQUITECTURA_ML_Y_BENCHMARKS.md](docs/07_ARQUITECTURA_ML_Y_BENCHMARKS.md) |
| Fórmulas matemáticas, complejidad, prueba exacta de McNemar y los **5 temas de demo pre-verificados** (UNA Puno) | [docs/10_METODOS_CRITERIOS_Y_TEMAS_DEMO.md](docs/10_METODOS_CRITERIOS_Y_TEMAS_DEMO.md) |
| Mentalidad, criterios y flujo profesional de 9 etapas de un ingeniero ML/MLOps (Chip Huyen + Google Rules) | [docs/02_PERFIL_CRITERIOS_Y_FLUJO_MLOPS.md](docs/02_PERFIL_CRITERIOS_Y_FLUJO_MLOPS.md) |
| Matriz de 9 riesgos y banco de respuestas a preguntas difíciles de la docente | [docs/03_CONSIDERACIONES_RIESGOS_Y_DEFENSA.md](docs/03_CONSIDERACIONES_RIESGOS_Y_DEFENSA.md) |
| Inventario completo de skills locales e instaladas | [docs/05_SKILLS_Y_ESTANDARES.md](docs/05_SKILLS_Y_ESTANDARES.md) |

### E. Datasets y Fuentes Externas Verificadas
| Si necesitas saber sobre... | Consulta este archivo |
|---|---|
| Wikispeedia (`data/raw/wikispeedia/`, 51,318 rutas, gotcha de encabezado) | [docs/datasets/01_wikispeedia.md](docs/datasets/01_wikispeedia.md) |
| Wikimedia Clickstream Nov 2026 (`eswiki`/`enwiki`, filtro `type == "link"`) | [docs/datasets/02_wikimedia_clickstream.md](docs/datasets/02_wikimedia_clickstream.md) |
| Wikipedia Action & REST API (EN/ES, enlaces internos, CC BY-SA 4.0) | [docs/datasets/03_wikipedia_api.md](docs/datasets/03_wikipedia_api.md) |
| ALICIA–CONCYTEC Perú (incl. tesis UNA Puno), LA Referencia y restricción anti-bot en Handles | [docs/datasets/04_alicia_concytec_y_la_referencia.md](docs/datasets/04_alicia_concytec_y_la_referencia.md) |
| arXiv (Atom + HTML full-text + PDF), DOAJ, CrossRef y carga de PDFs propios | [docs/datasets/05_arxiv_doaj_y_crossref.md](docs/datasets/05_arxiv_doaj_y_crossref.md) |
| Fuentes bloqueadas/limitadas (`OpenAlex 429`, `SciELO 403`, `Semantic Scholar 429`, `CORE 429`, `Europe PMC` timeout) | [docs/datasets/06_fuentes_bloqueadas_y_alternativas.md](docs/datasets/06_fuentes_bloqueadas_y_alternativas.md) |
| Auditoría final de calidad: **BEIR/SciFact**, **NanoSCIDOCS saneado**, **MESSIRVE/pe (Perú)**, **Wikibooks** y descartes | [docs/datasets/07_auditoria_calidad_y_beir_scifact.md](docs/datasets/07_auditoria_calidad_y_beir_scifact.md) |

### F. Biblioteca Científica de Artículos (Quipu + Sílabo SIS320)
| Si necesitas fundamento teórico o proyectos derivables de... | Consulta este archivo |
|---|---|
| Índice de referencias científicas y mapa al sílabo SIS320 | [docs/articulos/README.md](docs/articulos/README.md) |
| Navegación humana en grafos (`Wikispeedia` — West & Leskovec 2012) | [docs/articulos/01_human_wayfinding_wikispeedia.md](docs/articulos/01_human_wayfinding_wikispeedia.md) |
| Clustering K-Means, SGD, HAC Ward y Algoritmos Genéticos (U1 Sem. 2–3 + U2 Sem. 10–11) | [docs/articulos/02_clustering_particionado_y_jerarquico.md](docs/articulos/02_clustering_particionado_y_jerarquico.md) |
| Reducción de dimensiones: `NMF` y `PCA / TruncatedSVD` (U2 Sem. 12) | [docs/articulos/03_reduccion_dimensiones_nmf_y_svd.md](docs/articulos/03_reduccion_dimensiones_nmf_y_svd.md) |
| Detección de anomalías: `Isolation Forest`, `EIF` y `BOTracle` sin IP (U2 Sem. 13) | [docs/articulos/04_deteccion_anomalias_isolation_forest_y_bots.md](docs/articulos/04_deteccion_anomalias_isolation_forest_y_bots.md) |
| Aprendizaje por Refuerzo: `Q-Learning`, MDP y precarga (`DeePref`, `Athena` — U2 Sem. 14–17) | [docs/articulos/05_aprendizaje_refuerzo_y_precarga_predictiva.md](docs/articulos/05_aprendizaje_refuerzo_y_precarga_predictiva.md) |
| Recuperación científica híbrida (`BEIR`, `SciFact`, `SPECTER/SciDocs`, `MessIRve`) | [docs/articulos/06_recuperacion_cientifica_beir_scifact_scidocs_messirve.md](docs/articulos/06_recuperacion_cientifica_beir_scifact_scidocs_messirve.md) |
| MLOps, deuda técnica oculta y despliegue continuo (`Sculley 2015`, `Kreuzberger 2022`, `Huyen 2022`) | [docs/articulos/07_mlops_deuda_tecnica_y_despliegue_continuo.md](docs/articulos/07_mlops_deuda_tecnica_y_despliegue_continuo.md) |
| Aprendizaje móvil offline, conectividad intermitente y diferenciación (`Hoarding`, `OWeB`, `TMLR 2026`) | [docs/articulos/08_aprendizaje_movil_offline_y_estado_del_arte.md](docs/articulos/08_aprendizaje_movil_offline_y_estado_del_arte.md) |

---

## 4. Protocolo: Cómo Actualizar Cada Tipo de Cambio

| Tipo de cambio que se desea hacer | Documentos fuente a actualizar *(avisando al usuario primero)* | Verificación obligatoria posterior |
|---|---|---|
| Cambiar un endpoint REST, tabla SQL o store de IndexedDB | `docs/06_CONTRATOS_API_Y_BASE_DE_DATOS.md` (+ `docs/14_*` si cambia un flujo) | Actualizar Pydantic/TS types + correr `uv run pytest` y `pnpm build` |
| Cambiar un algoritmo, hiperparámetro o criterio de promoción ML | `docs/15_ARQUITECTURA_MODELO_ML_MLOPS.md`, `docs/16_METRICAS_EVALUACION_Y_VERSIONES_STACK.md` y `docs/17_ESTRATEGIA_PRUEBAS_Y_CRITERIOS_FILTRO.md` | Re-ejecutar benchmark reproducible + `uv run pytest` sin debilitar umbrales |
| Cambiar una pantalla, rol o componente visual | `docs/13_ARQUITECTURA_UI_UX.md` (+ `skills/quipu-role-ux/SKILL.md` si cambia una regla dura) | Verificar 6 estados UX, 100% inglés, `375px`/`1280px` y Playwright offline |
| Agregar/quitar un dataset o fuente externa | Crear/editar en `docs/datasets/` + actualizar rate limits en `docs/12_LIMITACIONES_Y_RESTRICCIONES.md` | Probar HTTP/rate limits reales y registrar en `docs/04_BITACORA_INVESTIGACION.md` |
| Cambiar proveedor cloud, versión de dependencia o cuota | `docs/08_HARDWARE_CLIS_Y_ESTRATEGIA_DEPLOY.md` y `docs/16_METRICAS_EVALUACION_Y_VERSIONES_STACK.md` | Regenerar `uv.lock` o `pnpm-lock.yaml` (nunca `npm`) |
| Completar cualquier unidad de trabajo o relevo de agente | `HANDOFF.md` + `docs/04_BITACORA_INVESTIGACION.md` *(reportar al usuario)* | Verificar que no haya enlaces rotos ni archivos prohibidos en `git status` |
