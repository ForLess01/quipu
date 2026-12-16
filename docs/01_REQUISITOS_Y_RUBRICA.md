# 01 — Requisitos del Curso (SIS320), Sílabo y Rúbrica Oficial

**Objetivo oficial de la Unidad 2:** desarrollar una aplicación con aprendizaje no supervisado y/o por refuerzo, desplegada en producción y con mantenimiento e integración continua automatizados. Este documento distingue la rúbrica y las fechas del curso de las evidencias que **Quipu** (*Predictive Offline Knowledge Engine*) se propone presentar.

Fuentes: [indicaciones del proyecto](../Indicaciones%20y%20Contenido%20del%20Curso/Indicaciones.md) y [sílabo SIS320](../Indicaciones%20y%20Contenido%20del%20Curso/Silabo_SIS320_y_Contenido_Unidad_2.md).

## 1. Marco académico y fechas críticas

| Ítem | Dato oficial verificado |
|---|---|
| **Curso / Código** | Aprendizaje de Máquina (`SIS320`) — Ciclo IX, Ingeniería de Sistemas, UNA Puno, 2026-II |
| **Docentes** | Ing. Mayenka Fernández Chambi · Ing. Alodia Flores Arnao |
| **Modalidad de equipo** | Hasta 4 estudiantes (trabajo individual prohibido). Quipu: **Grupo 5** |
| **Fechas de exposición** | **Miércoles 16 de diciembre de 2026 — Grupo 5, Puesto 1**. Segunda fecha: viernes 18 de diciembre |
| **Duración de exposición** | **20 a 25 minutos**; explicación técnica del producto final, incluidos el despliegue y las pruebas de los flujos |
| **Fecha del informe (sílabo)** | **18 de diciembre de 2026** (sección 8.2 del sílabo) |
| **Examen de Unidad 2** | **23 de diciembre de 2026** |
| **Peso de la Unidad 2** | 50% del promedio final del curso (`Promedio = 50% U1 + 50% U2`) |

---

## 2. Aplicación prevista del sílabo en Quipu

| Semana / Tema del sílabo | Técnica elegida por Quipu | Función prevista |
|---|---|---|
| **Sem. 10–11:** Agrupamiento | **K-Means** y **Ward jerárquico** | Organizar documentos recuperados para temas curados en grupos temáticos y un árbol de subtemas |
| **Sem. 12:** Reducción de dimensiones (PCA, NMF) | **TruncatedSVD** y **NMF** | Reducir TF-IDF bilingüe para agrupamiento y visualización 2D, y extraer tópicos interpretables |
| **Sem. 13:** Detección de anomalías | **Isolation Forest** | Poner en cuarentena sesiones anómalas de telemetría consentida antes del reentrenamiento |
| **Sem. 14–17:** Aprendizaje por refuerzo (MDP, recompensas, Markov) | **Q-Learning tabular** | Priorizar relevancia, cobertura temática y diversidad bajo el mismo presupuesto de bytes que la línea base Greedy |
| **Sem. 18 y proyecto U2:** Evaluación y mantenimiento en producción | **CI/CD/CT, monitoreo, registro de modelos y Champion–Challenger** | Demostrar con pruebas cómo se integra un cambio, se evalúa un candidato y se conserva o restaura una versión estable |

Las técnicas concretas, las métricas de investigación y los umbrales internos no son criterios de la docente. Véase el [scorecard de Quipu](16_METRICAS_EVALUACION_Y_VERSIONES_STACK.md).

---

## 3. Rúbrica oficial (20 puntos)

### Parte A — Explicación técnica (12 puntos)

| Criterio oficial | Puntos | Evidencia prevista por Quipu |
|---|---:|---|
| **1. Funcionamiento de la aplicación en inglés** | **3** | Mostrar la PWA en inglés: selección de un tema curado, descarga, cierre y reapertura en modo avión, búsqueda local, lectura y `Pending`. El contenido académico puede estar en inglés o español. |
| **2. Entrenamiento del modelo** | **3** | Explicar datasets, entrenamiento, características, hiperparámetros optimizados y métricas frente a líneas base, separando los experimentos de la evidencia de los pipelines. |
| **3. Despliegue de la aplicación** | **2** | Abrir por QR la URL HTTPS de producción: PWA en Vercel, API en Azure Container Apps con imagen de GHCR y PostgreSQL en Supabase. |
| **4. Pipelines de mantenimiento e IC** | **2** | Mostrar los 4 workflows reales en GitHub Actions (`CI`, `CD`, `CT`, `Monitoring`), Feature Store en Parquet con SHA-256 y Model Registry en el panel `/admin`. |
| **5. Pruebas de funcionamiento de mantenimiento e IC** | **2** | Presentar resultados verificables de un PR bloqueado por CI, una corrección desplegada por CD, un lote de prueba bloqueado antes de promoción y una reversión a una versión estable. |

### Parte B — Informe técnico para equipo TI + Video (8 puntos)

| Criterio oficial | Puntos | Evidencia prevista por Quipu |
|---|---:|---|
| **1. Herramientas, plataformas y aplicaciones necesarias para el despliegue, mantenimiento e integración continua** | **1** | Inventario del stack y justificación de cada elección; contrastar las versiones efectivas con los lockfiles al implementarlo. |
| **2. Organización del código fuente** | **1** | Árbol del repositorio, responsabilidad de cada módulo (separación `connectors/`, `ml/`, `mlops/`, `api/`, `offline/`), contratos de API y esquemas de datos. |
| **3. Consideraciones de despliegue inicial** | **1** | Guía paso a paso reproducible desde cero (variables de entorno, migraciones DB, build Docker, deploy Frontend/Backend, generación de Feature Store inicial, límites de free tier). |
| **4. Flujos de mantenimiento e integración continua** | **2** | Diagramas y runbooks operativos para TI: cuándo reentrenar, cómo interpretar la puerta Champion–Challenger, cómo auditar cuarentena, cómo ejecutar rollback y cómo verificar salud del sistema. |
| **5. Video grabado de la exposición** | **3** | Entregar la URL de la grabación junto con el informe técnico y verificar que la docente pueda acceder. |

## 4. Control interno antes de la sustentación

Quipu aún no tiene aplicación, despliegue ni ejecuciones de los workflows. Los siguientes ítems son evidencias por obtener, no requisitos adicionales de la docente. Las fechas ordenan el trabajo: no justifican reducir el estándar de calidad ni dar por cumplida una prueba pendiente.

- [ ] Toda la interfaz de usuario (botones, menús, estados, mensajes de error, panel `/admin`) está redactada en **inglés natural y profesional**.
- [ ] El QR apunta a la URL HTTPS de producción y carga la PWA instalable en móvil.
- [ ] Prueba física realizada en teléfono real: descargar paquete → activar modo avión → cerrar app por completo → reabrir → leer artículo y probar enlace ausente.
- [ ] Los cuatro workflows previstos en GitHub Actions tienen evidencia de ejecución satisfactoria.
- [ ] Existe evidencia real de un fallo bloqueado por CI y de un lote contaminado rechazado por la puerta MLOps.
- [ ] El informe técnico para TI está completo y el acceso a la URL del video está verificado.
