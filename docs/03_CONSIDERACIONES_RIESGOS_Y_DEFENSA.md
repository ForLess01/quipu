# 03 — Consideraciones Técnicas, Matriz de Riesgos y Defensa ante el Jurado

> **Propósito:** Anticipar todos los puntos de fallo (técnicos, de infraestructura, de datos y de sustentación) y dejar documentada la mitigación exacta antes de escribir una sola línea de código de producción.

---

## 1. Restricciones reales de plataforma verificadas

### 1.1 Límites de almacenamiento offline en PWA (Chrome vs Safari)
- **Chrome en Android:** cuota dinámica de hasta ~60% del espacio libre; política de desalojo LRU cuando el teléfono se queda sin espacio; soporta `navigator.storage.persist()` para proteger paquetes instalados.
- **Safari en iOS / iPadOS:** **regla crítica de 7 días** — WebKit borra IndexedDB y Cache Storage de sitios **no instalados** tras 7 días sin abrirlos. **Instalar la PWA en la pantalla de inicio** evita esta purga automática.
- **Reglas obligatorias en el código cliente:**
  1. Consultar `navigator.storage.estimate()` antes de iniciar una descarga y mostrar espacio usado vs disponible.
  2. Envolver toda escritura en IndexedDB/Cache en `try/catch` capturando `QuotaExceededError`.
  3. Confirmar `Ready Offline` **solo** después de verificar integridad (SHA-256 + existencia de todos los archivos del paquete y el shell de la PWA).

### 1.2 Límites del stack gratuito en la nube (2026)
- **Render Free Tier (Backend FastAPI):** `512 MB RAM`, `0.1 CPU`, **se suspende tras 15 minutos sin tráfico** con un *cold start* de **30 a 60 segundos**. Además, PostgreSQL gratuito de Render expira a los 30 días.
  - **Mitigación:** mantener el backend liviano (<180 MB RAM, sin PyTorch ni modelos pesados; usar `scikit-learn` + `TruncatedSVD` + `Q-Learning` tabular), usar **Supabase** para PostgreSQL y ejecutar `monitoring.yml` + un ping manual a `/api/health` 3 minutos antes de exponer.
- **Supabase Free Tier (PostgreSQL):** `500 MB` de base de datos, `5 GB` de transferencia mensual, se pausa tras **7 días de inactividad** (no afecta la sustentación).
- **Cloudflare Pages Free Tier (Frontend PWA):** CDN global **sin cold starts**, `100,000` req/día, `500` despliegues/mes, tamaño máximo por archivo estático `25 MiB`, HTTPS automático obligatorio para Service Workers.

---

## 2. Matriz completa de riesgos y mitigaciones

| ID | Categoría | Riesgo concreto | Probabilidad | Impacto | Mitigación obligatoria |
|---|---|---|---|---|---|
| **R1** | Infraestructura | **Cold start de 45 s en Render** justo cuando la docente escanea el QR | Alta | Alto | Ejecutar ping de precalentamiento (`/api/health`) 3 min antes de exponer; mostrar indicador elegante *"Waking up ML engine..."* si supera 3 s |
| **R2** | APIs externas | Caída, rate limit o lentitud de ALICIA, arXiv o DOAJ durante la demo en vivo | Media | Alto | Timeout estricto de `5 s` por conector en `asyncio.gather(return_exceptions=True)` + **Fallback automático a Snapshot Cache** local con etiqueta transparente (`Live` vs `Cached`) |
| **R3** | Datos / ML | Mezcla de idiomas EN+ES degrada NMF y K-Means (agrupa por idioma, no por tema) | Alta (ya observada) | Medio | Lista combinada de *stopwords* **EN + ES** + deduplicación por título normalizado |
| **R4** | Datos / ML | Envenenamiento de telemetría (reintentos duplicados, bots o pruebas de demo mezcladas) | Media | Alto | Restricción `UNIQUE(event_id)` en DB + separación por `environment` (`demo`/`pilot`/`prod`) + **Isolation Forest Quarantine Gate** |
| **R5** | Producto | Falso "modo offline": el navegador abre una pestaña cacheada por RAM pero falla al cerrar y reabrir | Media | Crítico | Configurar `vite-plugin-pwa` con precaché completo del App Shell + probar cierre total y reapertura real en modo avión + test automatizado en **Playwright (`setOffline(true)`)** |
| **R6** | Móvil / iOS | La docente prueba en iPhone sin instalar la PWA o bloquea cookies/storage | Media | Medio | Garantizar que el flujo funcione en pestaña normal HTTPS durante la sesión y mostrar aviso breve de *"Add to Home Screen for persistent offline storage"* |
| **R7** | Legal / Ética | Bloqueo anti-bot al seguir Handles DSpace de universidades desde ALICIA | Alta (ya observada) | Bajo | No hacer scraping de PDFs protegidos; almacenar offline el abstract y metadatos oficiales de la API de ALICIA + enlace externo |
| **R8** | Rúbrica | Olvidar que la UI debe estar **en inglés** o dejar textos mezclados en español | Media | Alto (3 pts) | Auditar 100% de cadenas de UI en inglés; el contenido académico de ALICIA puede aparecer en español con etiqueta `ES` dentro de la interfaz en inglés |
| **R9** | Tiempo | Sobredimensionar funcionalidades y llegar sin deploy o sin video mañana (Puesto 1) | Alta | Crítico | Construir por **cortes verticales**: primero MVP offline + ML/RL + CI/CD/CT desplegados; pulido visual al final; reservar 1 hora fija para grabar video y revisar informe |

---

## 3. Banco de preguntas difíciles del jurado (y respuestas técnicas)

### P1: *"¿Pero esto no es simplemente Google o Moodle con descargas?"*
**Respuesta:** Google devuelve una lista de enlaces que asumen conectividad continua y presupuesto infinito; sin señal, cada enlace falla. Moodle solo descarga manualmente cursos que un docente ya subió. OFFGRID toma una consulta libre, combina múltiples repositorios abiertos (incluyendo tesis de ALICIA–CONCYTEC y la UNA Puno), organiza el conocimiento automáticamente en subtemas sin intervención humana y usa **Q-Learning** para decidir qué paquete cabe en un presupuesto estricto de MB maximizando relevancia y diversidad — demostrando **+31% más utilidad que un ranking greedy tipo Google** bajo el mismo límite de espacio.

### P2: *"¿Por qué usan K-Means si en su prueba anterior de Wikispeedia empataba con coocurrencias?"*
**Respuesta:** Excelente observación. En Wikispeedia teníamos 35,000 rutas históricas previas sobre los mismos 4,600 artículos, por eso las coocurrencias ya capturaban casi toda la señal. Pero en búsqueda libre sobre papers nuevos de arXiv o tesis de ALICIA (**cold-start**), las coocurrencias son cero. Ahí K-Means, Clustering Jerárquico y NMF son indispensables para descubrir subtemas y definir los estados de diversidad sobre los que opera Q-Learning.

### P3: *"¿Qué pasa si un estudiante o un fallo de red manda datos basura o repetidos? ¿No se malogra el modelo?"*
**Respuesta:** Lo demostramos experimentalmente: repetir un lote 20 veces bajó la precisión Top-5 de `64.30%` a `63.78%`. Por eso implementamos **tres defensas en cascada**: (1) idempotencia por `event_id` único en PostgreSQL, (2) **Isolation Forest** como puerta de cuarentena que detecta sesiones anómalas (`30/30` detectadas en pruebas), y (3) puerta **Champion–Challenger** que rechaza cualquier candidato que empeore el promedio, degrade un segmento más de 2 pp o aumente desperdicio de bytes. Además, el panel TI permite **rollback en un clic** y el teléfono offline nunca sobreescribe una versión estable sin verificar SHA-256.

### P4: *"¿Cómo garantizan que no violan la privacidad del estudiante?"*
**Respuesta:** La telemetría viene **desactivada por defecto** (opt-in explícito). OFFGRID funciona al 100% sin compartir datos ni crear cuentas. Si el usuario acepta colaborar, nunca se envían apuntes, texto libre de búsquedas, GPS ni IP; solo identificadores seudónimos de decisiones y clics dentro del catálogo, con retención limitada y opción de purga local inmediata.

### P5: *"¿Dónde está el Aprendizaje por Refuerzo realmente?"*
**Respuesta:** En la formulación MDP de selección de paquete (`backend/app/ml/q_learning.py`): el estado es `(máscara_de_subtemas_cubiertos, tramo_de_presupuesto_restante)`, la acción elige de qué cluster temático incorporar el próximo documento óptimo en valor/byte, y la recompensa combina relevancia, cobertura de subtemas nuevos, diversidad de fuentes y penalización por costo en bytes. Lo demostramos en vivo comparando el paquete de Q-Learning contra Greedy Top-N.
