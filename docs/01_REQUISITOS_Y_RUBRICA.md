# 01 — Requisitos del Curso (SIS320), Sílabo y Rúbrica Oficial

> **Objetivo de este documento:** Garantizar cobertura verificable del **100% de los requisitos oficiales** de `Indicaciones.md` y `Silabo_SIS320_y_Contenido_Unidad_2.md` sin omitir criterios de calificación ni fechas clave.

## 1. Marco académico y fechas críticas

| Ítem | Dato oficial verificado |
|---|---|
| **Curso / Código** | Aprendizaje de Máquina (`SIS320`) — Ciclo IX, Ingeniería de Sistemas, UNA Puno, 2026-II |
| **Docentes** | Ing. Mayenka Fernández Chambi · Ing. Alodia Flores Arnao |
| **Modalidad de equipo** | Hasta 4 estudiantes (trabajo individual prohibido) — Equipo: **Grupo 5** |
| **Fecha de exposición** | **Miércoles 16 de diciembre de 2026 — Puesto 1 (primeros en exponer)** |
| **Duración de exposición** | **20 a 25 minutos** (explicación técnica + pruebas en vivo) |
| **Fecha del informe (sílabo)** | **18 de diciembre de 2026** (sección 8.2 del sílabo) |
| **Examen de Unidad 2** | **23 de diciembre de 2026** |
| **Peso de la Unidad 2** | 50% del promedio final del curso (`Promedio = 50% U1 + 50% U2`) |

---

## 2. Mapeo 1-a-1 con el Sílabo de la Unidad 2 (Semanas 10–18)

| Semana / Tema del Sílabo | Técnica en OFFGRID | Papel funcional real (no decorativo) |
|---|---|---|
| **Sem. 10–11:** Clustering particionado, jerárquico, densidad, K-Means | **K-Means** + **Clustering Jerárquico (Ward)** | Organiza resultados de búsqueda libre (*cold-start*) en clusters temáticos y árbol de subtemas; provee estados de diversidad a Q-Learning |
| **Sem. 12:** Reducción de dimensiones (PCA, NMF) | **TruncatedSVD (PCA)** + **NMF** | PCA comprime TF-IDF bilingüe y genera el mapa 2D de conocimiento; NMF extrae tópicos humanos interpretables para explicar por qué cada documento entra al paquete |
| **Sem. 13:** Detección de anomalías (Isolation Forest, KNN, outliers) | **Isolation Forest** | **Puerta de Cuarentena MLOps** en la ingesta de telemetría: bloquea bots, lotes duplicados y sesiones corruptas antes de reentrenar (`ROC-AUC = 1.0000` en prueba controlada) |
| **Sem. 14–17:** Aprendizaje por refuerzo (MDP, recompensas, Markov) | **Q-Learning tabular** | Selecciona el paquete óptimo bajo presupuesto estricto de bytes/tiempo maximizando relevancia + cobertura de temas + diversidad de fuentes (`+31%` utilidad vs greedy) |
| **Proyecto U2 + Bibliografía (Chip Huyen, 2022):** Producción y MLOps | **Feature Store + Model Registry + CI/CD/CT + Champion–Challenger + Rollback** | Mantenimiento e integración continua automatizados y demostrables en vivo |

---

## 3. Desglose exacto de la Rúbrica (20/20 puntos)

### Parte A — Explicación técnica en vivo (12 puntos)

| Criterio | Puntos | Qué debe verse en vivo para obtener puntaje completo |
|---|---:|---|
| **1. Funcionamiento de la aplicación en inglés** | **3** | Interfaz web/PWA **completamente en inglés**. Búsqueda libre, planificación de paquete, **apagado real de Wi-Fi y datos**, cierre/reapertura de la app, lectura offline verificada y registro de enlace faltante en `Pending`. |
| **2. Entrenamiento del modelo** | **3** | Explicar datasets reales (Wikispeedia + Clickstream + ALICIA/arXiv/Wiki/DOAJ), preprocesamiento (stopwords bilingües EN+ES, deduplicación), features, hiperparámetros optimizados y métricas comparadas contra baselines (sin *data leakage*). |
| **3. Despliegue de la aplicación** | **2** | URL pública HTTPS desplegada en producción (Cloudflare Pages + Render + Supabase), escaneable con QR desde el celular de la docente, con versión de app, catálogo y modelo visibles. |
| **4. Pipelines de mantenimiento e IC** | **2** | Mostrar los 4 workflows reales en GitHub Actions (`CI`, `CD`, `CT`, `Monitoring`), Feature Store en Parquet con SHA-256 y Model Registry en el panel `/admin`. |
| **5. Pruebas de funcionamiento de mantenimiento e IC** | **2** | Ejecutar y mostrar resultados reales de: (a) PR con error bloqueado por CI, (b) fix integrado y desplegado por CD, (c) lote contaminado/duplicado bloqueado por Isolation Forest + Champion–Challenger, y (d) rollback seguro a versión estable. |

### Parte B — Informe técnico para equipo TI + Video (8 puntos)

| Criterio | Puntos | Qué debe contener el entregable escrito |
|---|---:|---|
| **1. Herramientas, plataformas y aplicaciones** | **1** | Tabla completa con versiones exactas (React/Vite/PWA, FastAPI, Scikit-learn, Docker, PostgreSQL/Supabase, Render, Cloudflare Pages, GitHub Actions, Pytest, Playwright) y por qué se eligió cada una. |
| **2. Organización del código fuente** | **1** | Árbol del repositorio, responsabilidad de cada módulo (separación `connectors/`, `ml/`, `mlops/`, `api/`, `offline/`), contratos de API y esquemas de datos. |
| **3. Consideraciones de despliegue inicial** | **1** | Guía paso a paso reproducible desde cero (variables de entorno, migraciones DB, build Docker, deploy Frontend/Backend, generación de Feature Store inicial, límites de free tier). |
| **4. Flujos de mantenimiento e integración continua** | **2** | Diagramas y runbooks operativos para TI: cuándo reentrenar, cómo interpretar la puerta Champion–Challenger, cómo auditar cuarentena, cómo ejecutar rollback y cómo verificar salud del sistema. |
| **5. Video grabado de la exposición** | **3** | Grabación nítida (audio claro, pantalla legible, demostración en vivo completa y en inglés donde corresponde) subida a plataforma con URL pública accesible sin permisos bloqueados. |

> [!WARNING]
> **Dato estratégico:** **10 de los 20 puntos (50% de la nota)** dependen directamente de despliegue, pipelines MLOps, pruebas de CI/CT y su documentación operativa para TI, y **3 puntos adicionales** dependen exclusivamente del video. Nunca sacrificar el despliegue real, las pruebas automatizadas o el video por añadir pantallas cosméticas.

---

## 4. Checklist de cumplimiento previo a la sustentación

- [ ] Toda la interfaz de usuario (botones, menús, estados, mensajes de error, panel `/admin`) está redactada en **inglés natural y profesional**.
- [ ] El QR apunta a la URL HTTPS de producción y carga la PWA instalable en móvil.
- [ ] Prueba física realizada en teléfono real: descargar paquete → activar modo avión → cerrar app por completo → reabrir → leer artículo y probar enlace ausente.
- [ ] Los 4 workflows de GitHub Actions tienen al menos una ejecución verde real visible en la pestaña *Actions*.
- [ ] Existe evidencia real de un fallo bloqueado por CI y de un lote contaminado rechazado por la puerta MLOps.
- [ ] El informe técnico para TI y la URL pública del video están verificados en ventana incógnito.
