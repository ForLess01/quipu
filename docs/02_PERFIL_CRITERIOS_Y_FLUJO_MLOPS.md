# 02 — Perfil, Criterios, Skills y Flujo de Trabajo de un Ingeniero ML/MLOps Profesional

**Criterio de trabajo en Quipu:** medir contra una línea base simple y exigir evidencia antes de promover un modelo. El flujo combina la bibliografía complementaria del sílabo (Chip Huyen, *Designing Machine Learning Systems*, 2022) y las *Google Rules of Machine Learning*. Las metas de ingeniería de este documento no forman parte de la [rúbrica oficial](01_REQUISITOS_Y_RUBRICA.md).

---

## 1. Mentalidad y criterios de un profesional ML/MLOps

Un ingeniero senior de sistemas de ML no empieza abriendo un notebook a entrenar algoritmos al azar. Aplica **8 criterios innegociables**:

| Principio | Error común | Práctica recomendada | Aplicación en Quipu |
|---|---|---|---|
| **1. Problema antes que algoritmo** | Mete 7 algoritmos porque están en el sílabo | Define la métrica de negocio/usuario primero y exige que cada modelo gane a un baseline simple | Cada algoritmo tiene un rol causal (NMF/K-Means para cold-start, Isolation Forest para cuarentena, Q-Learning para presupuesto MB) |
| **2. Datos limpios > Modelo complejo** | Entrena sobre datos crudos sin inspeccionar | Perfila nulos, duplicados, encodings, sesgos de muestreo y fugas antes de modelar | Detectamos encabezado con espacios en Wikispeedia, duplicados en ALICIA y stopwords bilingües EN+ES antes de escribir la app |
| **3. Cero *Data Leakage* y splits realistas** | Hace `train_test_split` aleatorio en series temporales | Usa splits **cronológicos estrictos** y separa sesión completa en un solo conjunto | Split temporal en Wikispeedia (`train < valT <= val < testT <= test`) y exclusión de descargas automáticas como señal de interés |
| **4. Reentrenar ≠ mejorar** | Sobrescribe producción al terminar el entrenamiento | Define **Champion–Challenger** con umbrales, comparaciones por segmento e intervalo de confianza | Conservar el Champion si el candidato no supera las compuertas del [scorecard vigente](16_METRICAS_EVALUACION_Y_VERSIONES_STACK.md) |
| **5. Arquitectura desacoplada** | Acopla obtención de datos, entrenamiento y UI | Separa **Conectores → Feature Store → Entrenamiento → Registro → Inferencia → UI** | Ante fallos de fuentes habilitadas, recurrir a la instantánea curada en vez de bloquear el flujo |
| **6. Offline-first y degradación elegante** | Asume red perfecta y APIs siempre en 200 OK | Maneja timeouts, `QuotaExceededError`, verificación SHA-256 y fallback manual sin romper la app | Si no hay modelo compatible o falla la red, el cliente conserva la última versión verificada o permite selección manual |
| **7. Automatización verificable** | Se limita a pruebas locales | CI verifica los cambios antes de CD; CT evalúa candidatos con un registro versionado | Cuatro workflows de GitHub Actions y reversión auditada, pendientes de implementación y prueba |
| **8. Privacidad y honestidad científica** | Recolecta datos por defecto y confunde estimaciones con mediciones | Exige consentimiento explícito, minimiza los datos y declara límites | Telemetría desactivada por defecto (`OFF`), `elapsed_ms` relativo al inicio de la sesión y resultados experimentales separados de la evidencia operativa |

---

## 2. Competencias técnicas para implementar Quipu

1. **Ingeniería de Datos y Contratos:** HTTP/REST/Atom, manejo de `User-Agent`, rate limits, normalización Unicode/URL, deduplicación determinística, formato columnar **Parquet** y validación de esquemas (**Pydantic**).
2. **Machine Learning Aplicado (Scikit-learn / NumPy):** NLP clásico escalable (`TF-IDF` bilingüe), descomposición matricial (`TruncatedSVD`, `NMF`), clustering y métricas intrínsecas (`K-Means`, `AgglomerativeClustering`, Silhouette), detección de anomalías (`IsolationForest`) y diseño de **MDPs tabulares (`Q-Learning`)** con función de recompensa acotada y evaluada contra baselines.
3. **Ingeniería backend y APIs (`uv`):** FastAPI asíncrono, consultas multifuente con límites por conector, persistencia idempotente (`UNIQUE(event_id)`) y contenedor Docker liviano. El presupuesto de memoria se estima en la [arquitectura ML](15_ARQUITECTURA_MODELO_ML_MLOPS.md); el uso real se medirá en el despliegue.
4. **Ingeniería frontend offline-first (`pnpm`):** React y TypeScript, Service Worker y Cache Storage para la interfaz, e IndexedDB para documentos y apuntes. Verificar cuota e integridad con SHA-256; mantener la búsqueda libre en el dispositivo. La [búsqueda federada](06_CONTRATOS_API_Y_BASE_DE_DATOS.md) identifica el tema únicamente por el `topic_id` de uno de los [cinco temas curados](10_METODOS_CRITERIOS_Y_TEMAS_DEMO.md), sin enviar texto libre.
5. **MLOps & DevOps:** **Feature Store** versionado, **Model Registry** inmutable, **GitHub Actions** (CI/CD/CT/Monitoring), **Pytest** (tests unitarios + pruebas de envenenamiento de datos) y **Playwright** (E2E real simulando `context.setOffline(true)`).
6. **Comunicación Técnica y Operación TI:** Documentación orientada a baja carga cognitiva (*runbooks* reproducibles, diagramas claros, registro de decisiones arquitectónicas y respuesta directa basada en evidencia).

---

## 3. Flujo profesional de desarrollo end-to-end (9 etapas)

```mermaid
flowchart LR
    E1["1. Discovery &\nRúbrica"] --> E2["2. Auditoría de\nDatos y APIs"]
    E2 --> E3["3. Contratos &\nFeature Store"]
    E3 --> E4["4. Baseline +\nExperimentos ML/RL"]
    E4 --> E5["5. Backend API +\nMLOps Registry"]
    E5 --> E6["6. Frontend PWA\nOffline-First"]
    E6 --> E7["7. CI/CD/CT &\nPlaywright Offline"]
    E7 --> E8["8. Deploy Prod +\nPruebas de Caos"]
    E8 --> E9["9. Runbook TI &\nDemostración"]
```

### Detalle operativo de cada etapa (criterio de salida — *Definition of Done*)

La auditoría de datos, las pruebas de fuentes y los experimentos de investigación se documentan en la [bitácora](04_BITACORA_INVESTIGACION.md) y el [scorecard](16_METRICAS_EVALUACION_Y_VERSIONES_STACK.md). El Feature Store semilla no equivale a un pipeline operativo: todavía no hay aplicación, despliegue ni ejecuciones de CI/CD/CT/Monitoring. El [estado vivo](../HANDOFF.md) registra qué queda por hacer.

1. **Descubrimiento y alcance:** Definir el problema, la diferenciación del producto, los perfiles de usuario y las evidencias para la rúbrica.
2. **Auditoría de datos y APIs:** Verificar las fuentes, descargar los datasets disponibles y registrar fallos, bloqueos y problemas de procesamiento.
3. **Contratos de datos y Feature Store:** Definir modelos Pydantic (`SearchRequest`, `Document`, `PackManifest`, `TelemetryEvent`, `ModelRelease`) y script determinístico que genera el snapshot Parquet con hash SHA-256.
4. **Líneas base y modelos versionados:** Implementar el pipeline ML/RL reproducible, versionar artefactos y contrastar la cobertura de Q-Learning con Greedy bajo el mismo presupuesto; aplicar a cada modelo los criterios de `docs/16`.
5. **Backend, registro y persistencia:** Verificar los límites y el respaldo por instantánea de los conectores, la idempotencia de telemetría, las rutas `/admin/*` y la imagen del backend.
6. **Frontend PWA en inglés:** Interfaz limpia orientada a móvil y escritorio, descarga atómica a IndexedDB, verificación SHA-256 y modo avión comprobado en navegador real.
7. **Automatización CI/CD/CT/Monitoring:** Los 4 workflows en GitHub Actions ejecutándose en verde; prueba deliberada de un PR roto bloqueado por CI.
8. **Despliegue y pruebas de fallo:** Conectar la PWA en Vercel, la API en Azure Container Apps (imagen `linux/amd64` en GHCR) y PostgreSQL en Supabase. Verificar modo avión en teléfono físico, cuarentena de un lote de prueba y reversión.
9. **Informe TI y video:** Documentar las ejecuciones observadas de los workflows y verificar el acceso a la grabación. Si falta evidencia, declararla pendiente; la fecha de exposición no reduce los criterios de salida.

---

## 4. Anti-patrones prohibidos en este proyecto

- **NO** hacer scraping evadiendo retos anti-bot (`403` de SciELO o Anubis de DSpace).
- **NO** subir credenciales, tokens ni archivos `.env` al repositorio.
- **NO** entrenar sobre el conjunto de prueba ni mezclar eventos de demostración con eventos de producción.
- **NO** promover automáticamente un modelo solo porque terminó el entrenamiento sin pasar la puerta Champion–Challenger.
- **NO** incluir texto en español en los controles principales de la UI desplegada (respetar el criterio de inglés de la rúbrica).
