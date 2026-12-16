# Artículo 07 — MLOps, Deuda Técnica Oculta y Operación Continua de Sistemas de ML en Producción

## 1. Fichas bibliográficas verificadas

| Ref. | Título y Autores | Publicación / arXiv / URL verificada | Licencia / Acceso |
|---|---|---|---|
| **A** | *Hidden Technical Debt in Machine Learning Systems* — D. Sculley, Gary Holt, Daniel Golovin, Eugene Davydov, Todd Phillips, Dietmar Ebner, Vinay Chaudhary, Michael Young, Jean-François Crespo, Dan Dennison (Google) | *Advances in Neural Information Processing Systems 28 (NeurIPS 2015)*, pp. 2503–2511 · URL: `https://proceedings.neurips.cc/paper_files/paper/2015/file/86df7dcfd896fcaf2674f757a2463eba-Paper.pdf` | Acceso abierto (NeurIPS Proceedings) |
| **B** | *Machine Learning Operations (MLOps): Overview, Definition, and Architecture* — Dominik Kreuzberger, Niklas Kühl, Sebastian Hirschl | *IEEE Access / arXiv*: `https://arxiv.org/abs/2205.02302v3` (`cs.LG`, 2022) | Preprint arXiv (verificar licencia en registro oficial) |
| **C** | *Designing Machine Learning Systems* — Chip Huyen *(bibliografía complementaria oficial del Sílabo SIS320)* | O'Reilly Media, 2022 | Referencia oficial del Sílabo SIS320 (Sección IX.1) |

**Relación directa con el Sílabo SIS320:** **Unidad 2 — Proyecto en Producción (50% de la rúbrica = 10/20 puntos)**: despliegue en producción, pipelines automatizados de integración y mantenimiento continuo (CI/CD/CT/Monitoring), pruebas vivas e informe técnico para equipo TI.

---

## 2. Conceptos y hallazgos verificados

### 2.1 Las trampas invisibles de los sistemas ML en producción (Sculley et al., 2015)
Sculley et al. demuestran que el código del algoritmo ML es apenas una pequeña caja dentro de un sistema real; el 90% del riesgo vive en la infraestructura circundante:
1. **Bucles de retroalimentación ocultos (*Hidden Feedback Loops*):** Un sistema recomendador que solo entrena sobre lo que él mismo mostró amplifica su propio sesgo de selección.
2. **Cambios silenciosos en datos y fuentes externas (*Data Dependencies / Unstable Sources*):** Una API externa que cambia formato o se cae puede degradar silenciosamente el modelo sin lanzar errores obvios si no hay validación de esquema.
3. **Selvas de pipelines (*Pipeline Jungles*) y deuda de configuración:** Scripts manuales no reproducibles sin versionamiento de datasets ni modelos impiden auditar o revertir despliegues fallidos.

### 2.2 Arquitectura integral de MLOps (Kreuzberger, Kühl & Hirschl, 2022)
A partir de revisión de literatura, herramientas y entrevistas a expertos industriales, Kreuzberger et al. sintetizan los componentes obligatorios de una arquitectura MLOps profesional:
- **Principios:** Automatización CI/CD/CT, versionamiento conjunto de código + datos + modelos, reproducibilidad de experimentos, pruebas continuas (*data validation*, *model evaluation*, *infrastructure tests*) y monitoreo post-despliegue.
- **Componentes arquitectónicos clave:** **Feature Store**, **Model Registry**, **Pipeline Orchestrator (CI/CD/CT)**, **Automated Evaluation Gate** y **Monitoring Service** con capacidad de disparar reentrenamiento o *rollback*.

---

## 3. Aplicación directa en `Quipu`

| Riesgo / Principio de la literatura | Implementación verificable en `Quipu` |
|---|---|
| **Bucle de retroalimentación oculto (Sculley)** | Quipu no solo registra los clics sobre artículos descargados (`downloaded_hit`), sino explícitamente las **necesidades insatisfechas offline** (`offline_miss` y `pending_queued`) para que el reentrenamiento no aprenda solo su propio sesgo. |
| **Dependencias de datos inestables (Sculley)** | Comprobado en vivo el 15-Dic-2026: `ALICIA` dio 5/5 timeouts, `CrossRef` daba 80% sin abstract sin filtro y `NanoSCIDOCS_es` tenía 355 alucinaciones LLM. Quipu aplica **contratos estrictos de validación, cuarentena `Isolation Forest`, timeouts de 5 s y Feature Store versionado con SHA-256** (`data/feature_store/manifest.json`). |
| **Evaluación automatizada antes de promover (Kreuzberger + Huyen)** | Flujo **Champion–Challenger** con 8 compuertas bloqueantes (`N >= 500`, `Δ >= +1.0 pp`, **IC 95% Bootstrap Pareado > 0**, **McNemar $p < 0.05$**, peor cuartil `>= -2.0 pp`, bytes `<= +1.0 pp`, integridad 100%, test Playwright offline). Un lote 20× duplicado (`63.78%`) es **rechazado automáticamente**. |
| **4 Pipelines automatizados + Rollback** | GitHub Actions ejecuta `ci.yml`, `cd.yml`, `ct_retrain.yml` y `monitoring.yml`; el Model Registry conserva versiones inmutables permitiendo **rollback en 1 clic** desde `/admin`. |

---

## 4. Otros proyectos derivables con los conocimientos de SIS320

1. **Plataforma MLOps de predicción de demanda de camas hospitalarias / triaje (Puno):** Aplicar Feature Store + CI/CD/CT + monitoreo de *data drift* estacional (friaje vs temporada seca) con rollback automático si sube el error por segmento etario.
2. **Sistema de detección continua de deserción universitaria con gobernanza ética:** Combinar reentrenamiento semestral automatizado (CT) con pruebas por cohorte/facultad (evitando degradación >2 pp en grupos minoritarios) y tablero de auditoría TI.
3. **Pipeline MLOps de monitoreo de calidad del agua del Lago Titicaca:** Ingestar series periódicas de sensores/laboratorio, validar anomalías con Isolation Forest antes de reentrenar modelos predictivos y versionar cada modelo publicado.

---

## 5. Defensa ante el jurado

- **Pregunta probable:** *¿Por qué construyeron un panel `/admin` con Champion–Challenger, Isolation Forest y Rollback si el modelo base ya funcionaba?*
- **Respuesta técnica:** Siguiendo a **Sculley et al. (2015)**, **Kreuzberger et al. (2022)** y **Chip Huyen (2022)** (bibliografía del sílabo), un modelo en producción se degrada inevitablemente si se reentrena a ciegas. Lo probamos experimentalmente en Wikispeedia: incorporar un lote duplicado 20× hace caer la precisión de **`64.30%` a `63.78%`**. Nuestra arquitectura MLOps impide que datos corruptos lleguen al estudiante y demuestra en vivo los 4 pipelines automatizados exigidos por el 50% de la rúbrica.
