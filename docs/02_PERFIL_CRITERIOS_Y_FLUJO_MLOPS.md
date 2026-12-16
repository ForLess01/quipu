# 02 — Perfil, Criterios, Skills y Flujo de Trabajo de un Ingeniero ML/MLOps Profesional

> **Propósito:** Eliminar "lagunas mentales" sobre cómo piensa, decide, diseña y opera un profesional de Machine Learning en producción — alineado con la bibliografía complementaria oficial del sílabo (**Chip Huyen, *Designing Machine Learning Systems*, O'Reilly 2022**) y las *Google Rules of Machine Learning*.

---

## 1. Mentalidad y criterios de un profesional ML/MLOps

Un ingeniero senior de sistemas de ML no empieza abriendo un notebook a entrenar algoritmos al azar. Aplica **8 criterios innegociables**:

| Principio | Qué hace un novato | Qué hace un profesional | Cómo se aplica en OFFGRID |
|---|---|---|---|
| **1. Problema antes que algoritmo** | Mete 7 algoritmos porque están en el sílabo | Define la métrica de negocio/usuario primero y exige que cada modelo gane a un baseline simple | Cada algoritmo tiene un rol causal (NMF/K-Means para cold-start, Isolation Forest para cuarentena, Q-Learning para presupuesto MB) |
| **2. Datos limpios > Modelo complejo** | Entrena sobre datos crudos sin inspeccionar | Perfila nulos, duplicados, encodings, sesgos de muestreo y fugas antes de modelar | Detectamos encabezado con espacios en Wikispeedia, duplicados en ALICIA y stopwords bilingües EN+ES antes de escribir la app |
| **3. Cero *Data Leakage* y splits realistas** | Hace `train_test_split` aleatorio en series temporales | Usa splits **cronológicos estrictos** y separa sesión completa en un solo conjunto | Split temporal en Wikispeedia (`train < valT <= val < testT <= test`) y exclusión de descargas automáticas como señal de interés |
| **4. Reentrenar ≠ Mejorar** | Sobrescribe producción cada vez que corre `train.py` | Implementa **Champion–Challenger** con umbrales prefijados, segmentos e intervalo de confianza | Si un candidato mejora <1 pp, empeora un segmento >2 pp o aumenta bytes inútiles >1 pp, **se conserva el Champion** |
| **5. Arquitectura desacoplada** | Acopla scraping, entrenamiento y UI en un solo archivo | Separa **Conectores → Feature Store → Entrenamiento → Registry → Inferencia → UI** | Si mañana cae OpenAlex o SciELO, el resto del sistema y la caché del Feature Store siguen operando |
| **6. Offline-first y degradación elegante** | Asume red perfecta y APIs siempre en 200 OK | Maneja timeouts, `QuotaExceededError`, verificación SHA-256 y fallback manual sin romper la app | Si no hay modelo compatible o falla la red, el cliente conserva la última versión verificada o permite selección manual |
| **7. Automatización verificable** | "En mi máquina funciona" | Todo cambio pasa por **CI** (tests + E2E offline) antes de **CD**; todo modelo pasa por **CT** con registro inmutable | 4 pipelines reales en GitHub Actions + rollback de 1 clic auditado |
| **8. Privacidad y honestidad científica** | Recolecta todo por defecto y maquilla métricas | Consentimiento opt-in explícito, minimización de datos y reporte honesto de límites | Telemetría apagada por defecto; constancia explícita de fuentes bloqueadas (`429`/`403`) y muestras limitadas |

---

## 2. Mapa de Skills técnicas requeridas para ejecutar OFFGRID

1. **Ingeniería de Datos y Contratos:** HTTP/REST/Atom, manejo de `User-Agent`, rate limits, normalización Unicode/URL, deduplicación determinística, formato columnar **Parquet** y validación de esquemas (**Pydantic**).
2. **Machine Learning Aplicado (Scikit-learn / NumPy):** NLP clásico escalable (`TF-IDF` bilingüe), descomposición matricial (`TruncatedSVD`, `NMF`), clustering y métricas intrínsecas (`K-Means`, `AgglomerativeClustering`, Silhouette), detección de anomalías (`IsolationForest`) y diseño de **MDPs tabulares (`Q-Learning`)** con función de recompensa acotada y evaluada contra baselines.
3. **Ingeniería Backend & APIs:** **FastAPI** asíncrono (`httpx` / `asyncio.gather` para consultas multi-fuente en paralelo con timeouts individuales), persistencia relacional (**PostgreSQL / SQLite**) con idempotencia (`UNIQUE(event_id)`), empaquetado **Docker** ligero (<512 MB RAM).
4. **Ingeniería Frontend Offline-First (PWA):** **React + TypeScript**, **Service Workers** (`vite-plugin-pwa`), **IndexedDB** (`idb`) para documentos y apuntes, **Cache Storage** para assets de interfaz, `navigator.storage.estimate()`, hashing **SHA-256** con Web Crypto API y cola de sincronización con backoff exponencial.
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

1. **Discovery y alcance:** Problema, diferenciación real (vs Google/Moodle), perfiles de usuario y criterios de rúbrica congelados (hecho).
2. **Auditoría real de datos y APIs:** Descarga y verificación HTTP real de todas las fuentes, registro de fallos/bloqueos y gotchas de parseo (hecho en `docs/datasets/` y `docs/04_BITACORA_INVESTIGACION.md`).
3. **Contratos de datos y Feature Store:** Definir modelos Pydantic (`SearchRequest`, `Document`, `PackManifest`, `TelemetryEvent`, `ModelRelease`) y script determinístico que genera el snapshot Parquet con hash SHA-256.
4. **Baseline y modelos versionados:** Implementar pipeline ML/RL reproducible con semilla fija (`random_state=42`), serialización de artefactos y tests automáticos que prueben que Q-Learning supera a Greedy y que Isolation Forest bloquea lotes tóxicos.
5. **Backend + Registry + Persistencia:** FastAPI con conectores resilientes (timeout 5 s por fuente + fallback a snapshot local), tabla `events` idempotente, endpoints `/admin/*` y Dockerfile probado localmente.
6. **Frontend PWA en inglés:** Interfaz limpia orientada a móvil y escritorio, descarga atómica a IndexedDB, verificación SHA-256 y modo avión comprobado en navegador real.
7. **Automatización CI/CD/CT/Monitoring:** Los 4 workflows en GitHub Actions ejecutándose en verde; prueba deliberada de un PR roto bloqueado por CI.
8. **Deploy en producción y pruebas de caos:** Cloudflare Pages + Render + Supabase conectados; prueba de modo avión en teléfono físico + prueba de lote envenenado en CT + prueba de rollback.
9. **Informe TI y Video:** Redacción del informe técnico con evidencias reales de los pipelines y grabación verificada de la exposición.

---

## 4. Anti-patrones prohibidos en este proyecto

- **NO** hacer scraping evadiendo retos anti-bot (`403` de SciELO o Anubis de DSpace).
- **NO** subir credenciales, tokens ni archivos `.env` al repositorio.
- **NO** entrenar sobre el conjunto de prueba ni mezclar eventos de demostración con eventos de producción.
- **NO** promover automáticamente un modelo solo porque terminó el entrenamiento sin pasar la puerta Champion–Challenger.
- **NO** incluir texto en español en los controles principales de la UI desplegada (respetar el criterio de inglés de la rúbrica).
