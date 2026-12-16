# 03 — Consideraciones Técnicas, Matriz de Riesgos y Defensa ante el Jurado

**Criterio de defensa de Quipu:** distinguir los resultados de investigación de las mitigaciones diseñadas y las pruebas de producto pendientes. Todavía no hay aplicación desplegada ni evidencia de ejecución de los workflows.

---

## 1. Restricciones que hay que verificar antes de la demostración

### 1.1 Almacenamiento offline

No se debe prometer retención indefinida: la disponibilidad depende del navegador y del dispositivo. Consultar los [límites de producto](12_LIMITACIONES_Y_RESTRICCIONES.md) y verificar Chrome en Android y Safari en iOS con el dispositivo real.

1. Consultar `navigator.storage.estimate()` antes de descargar y manejar `QuotaExceededError` sin dañar los paquetes previos.
2. Mostrar `Ready Offline` solo cuando estén presentes el shell de la PWA y todos los archivos del paquete con integridad SHA-256 verificada.
3. Cerrar y reabrir la PWA en modo avión; una pestaña ya abierta no demuestra el arranque offline.

### 1.2 Disponibilidad y consumo en producción

El stack aprobado es **Vercel + Azure Container Apps + GHCR + Supabase**. Antes de exponer, verificar la URL HTTPS, la revisión activa del backend y `db_ok` en `/api/health`. Las cuotas y límites se consultan en el [scorecard y versiones del stack](16_METRICAS_EVALUACION_Y_VERSIONES_STACK.md); el [plan de despliegue](08_HARDWARE_CLIS_Y_ESTRATEGIA_DEPLOY.md) define la configuración prevista. El arranque en frío, la latencia y la memoria aún no se han medido en producción.

---

## 2. Matriz completa de riesgos y mitigaciones

| ID | Categoría | Riesgo concreto | Probabilidad | Impacto | Mitigación obligatoria |
|---|---|---|---|---|---|
| **R1** | Infraestructura | Arranque en frío de Azure Container Apps o Supabase no disponible al abrir el QR | Alta | Alto | Comprobar `/api/health` y la conexión a la base de datos antes de la demo; mantener una réplica lista durante la ventana de exposición según el plan de despliegue |
| **R2** | APIs externas | Caída, rate limit o lentitud de las fuentes durante la demostración | Media | Alto | Aplicar los límites por conector y usar la instantánea curada de respaldo; distinguir `Live` de `Cached` |
| **R3** | Datos / ML | Mezcla de idiomas EN+ES degrada NMF y K-Means (agrupa por idioma, no por tema) | Alta (ya observada) | Medio | Lista combinada de *stopwords* **EN + ES** + deduplicación por título normalizado |
| **R4** | Datos / ML | Envenenamiento de telemetría (reintentos duplicados, bots o pruebas de demo mezcladas) | Media | Alto | Restricción `UNIQUE(event_id)` en DB + separación por `environment` (`demo`/`pilot`/`prod`) + **Isolation Forest Quarantine Gate** |
| **R5** | Producto | Falso "modo offline": el navegador abre una pestaña cacheada por RAM pero falla al cerrar y reabrir | Media | Crítico | Configurar `vite-plugin-pwa` con precaché completo del App Shell + probar cierre total y reapertura real en modo avión + test automatizado en **Playwright (`setOffline(true)`)** |
| **R6** | Móvil / iOS | Safari limita el almacenamiento o el usuario no instala la PWA | Media | Medio | Probar la pestaña HTTPS y la PWA instalada por separado; explicar los límites y no prometer persistencia permanente |
| **R7** | Legal / Ética | Bloqueo anti-bot al seguir Handles DSpace de universidades desde ALICIA | Alta (ya observada) | Bajo | No hacer scraping de PDFs protegidos; almacenar offline el abstract y metadatos oficiales de la API de ALICIA + enlace externo |
| **R8** | Rúbrica | Olvidar que la UI debe estar **en inglés** o dejar textos mezclados en español | Media | Alto (3 pts) | Auditar 100% de cadenas de UI en inglés; el contenido académico de ALICIA puede aparecer en español con etiqueta `ES` dentro de la interfaz en inglés |
| **R9** | Tiempo | Llegar a la [exposición](01_REQUISITOS_Y_RUBRICA.md) sin despliegue, pruebas o grabación | Alta | Crítico | Secuenciar el trabajo por flujos completos y reservar tiempo para comprobar la grabación y el informe. No recortar pruebas, umbrales ni requisitos por la fecha; informar qué evidencia queda pendiente |

---

## 3. Banco de preguntas difíciles del jurado (y respuestas técnicas)

### P1: *"¿Pero esto no es simplemente Google o Moodle con descargas?"*
**Respuesta:** La diferencia que Quipu debe demostrar es el empaquetado predictivo: seleccionar un tema curado, organizar resultados de fuentes abiertas y descargar un paquete verificable que respete el presupuesto de bytes. El comparador es Greedy Top-N bajo el mismo límite, no Google ni Moodle. Los resultados del [scorecard](16_METRICAS_EVALUACION_Y_VERSIONES_STACK.md) son experimentales, no mediciones de la aplicación.

### P2: *"¿Por qué usan K-Means si en su prueba anterior de Wikispeedia empataba con coocurrencias?"*
**Respuesta:** Son usos distintos. El benchmark de Wikispeedia aprovecha rutas históricas para predecir navegación. En la recuperación académica por temas curados puede haber documentos sin historial de navegación; el agrupamiento y NMF organizan esos documentos por contenido. Se evalúa cada tarea con su propia línea base.

### P3: *"¿Qué pasa si un estudiante o un fallo de red manda datos basura o repetidos? ¿No se malogra el modelo?"*
**Respuesta:** El scorecard documenta la degradación experimental de Top-5 al duplicar un lote. Las defensas previstas son la idempotencia por `event_id`, la cuarentena de sesiones anómalas y las compuertas Champion–Challenger antes de promover un candidato. La prueba de extremo a extremo debe confirmar que el lote bloqueado no cambia la versión activa; la reversión y la integridad SHA-256 se verifican por separado.

### P4: *"¿Cómo garantizan que no violan la privacidad del estudiante?"*
**Respuesta:** La búsqueda libre se queda en el dispositivo. Para la búsqueda federada, `POST /api/search` identifica el tema únicamente por el `topic_id` seleccionado de uno de los [cinco temas curados](10_METODOS_CRITERIOS_Y_TEMAS_DEMO.md). La telemetría se diseña desactivada por defecto (`OFF`) y requiere consentimiento; no incluye apuntes, texto libre, GPS ni IP en los payloads de la aplicación. Los eventos usan `elapsed_ms` relativo al inicio de la sesión, no la hora de recepción del servidor. Los filtros y el formato de eventos se definen en el [contrato API](06_CONTRATOS_API_Y_BASE_DE_DATOS.md).

### P5: *"¿Dónde está el Aprendizaje por Refuerzo realmente?"*
**Respuesta:** En el [MDP de selección de paquetes](15_ARQUITECTURA_MODELO_ML_MLOPS.md): el estado combina los subtemas cubiertos con el tramo de presupuesto restante; la acción selecciona el siguiente documento desde un grupo temático y la recompensa pondera relevancia, cobertura, diversidad y costo en bytes. La demostración prevista compara Q-Learning y Greedy Top-N con el mismo presupuesto.
