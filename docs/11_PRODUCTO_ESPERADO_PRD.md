# 11 — Definición del Producto Esperado (PRD — Quipu v1.0)

> **Visión de producto.** **`Quipu`** (*Predictive Offline Knowledge Engine*) es una **Progressive Web App (PWA) de investigación académica offline-first** de nivel profesional — no un demostrador básico ni un buscador estático. Transforma consultas académicas en lenguaje natural en **paquetes de estudio autocontenidos, comprimidos, verificados criptográficamente (SHA-256) y optimizados por Machine Learning y Aprendizaje por Refuerzo**, gobernados por una consola MLOps con Champion–Challenger, cuarentena de anomalías y rollback en producción.

---

## 1. Qué diferencia a un producto profesional de un MVP básico

| Dimensión | Proyecto estudiantil básico | **Producto esperado: Quipu v1.0** |
|---|---|---|
| **Interfaz e identidad** | Plantilla genérica con tablas crudas y botones sin estado | PWA instalable **100% en inglés**, identidad visual propia (`Quipu` Propuesta 10), tipografía editorial de lectura, responsive real (`375 px`–`1800 px`), modo oscuro/claro y los 6 estados UX completos |
| **Motor de búsqueda** | Lista fija de 15 artículos o búsqueda exacta por título | **Motor dual:** (1) Búsqueda libre multifuente en paralelo (**Wikipedia, Wikibooks, arXiv HTML comprimido 81%, ALICIA–CONCYTEC Perú, LA Referencia, DOAJ, CrossRef + PDFs propios**) con ranking **Híbrido BM25 + TF-IDF + SVD** validado en **BEIR/SciFact**; (2) Modo **Ruta Guiada (`Start → Goal`)** sobre grafo Wikispeedia/Clickstream |
| **Transparencia del ML** | "Caja negra" que escupe una lista sin explicar por qué | **Mapa 2D PCA interactivo**, etiquetas de tópicos **NMF**, árbol jerárquico de subtemas y **comparador en vivo Q-Learning vs Greedy Top-N** mostrando cobertura temática, diversidad de fuentes y bytes ahorrados |
| **Experiencia offline real** | Solo funciona si no recargas la pestaña | Descarga atómica a **IndexedDB** + precaché de App Shell (Service Worker), verificación **SHA-256** por archivo, **estudio de lectura** con notas locales y ajuste tipográfico, enlaces rotulados `Saved Offline` vs `Requires Internet` y cola `Pending` persistente tras cerrar la app en modo avión |
| **Operación MLOps (`/admin`)** | Script `train.py` manual en laptop | Consola TI real con telemetría opt-in idempotente (`UNIQUE(event_id)`), **Isolation Forest Quarantine Gate**, **Champion–Challenger** (Bootstrap 95% CI + McNemar $p$-value + cuartiles), **Model Registry inmutable**, **Rollback 1-clic auditado** y **4 pipelines GitHub Actions** (CI con Playwright offline, CD, CT, Monitoring) |

---

## 2. Arquitectura funcional de los 5 módulos del producto

### Módulo 1 — `Explore` (Smart Bilingual Academic Discovery)
- **Barra de búsqueda libre** en lenguaje natural con 5 chips de acceso rápido pre-verificados (ej. *"AI and precision agriculture for quinoa frost in the Altiplano"*, *"Automation models applied in Peru"*, *"Solar photovoltaic renewable energy in the High Andes"*).
- **Controles de presupuesto y contexto:**
  - `Storage Budget` (`50 KB` / `250 KB` / `1 MB` / `5 MB`)
  - `Study Time` (`15` / `30` / `45 min`)
  - `Languages` (`EN + ES` por defecto, `EN only`, `ES only`)
  - `Sources` (toggles por fuente + botón **`Upload Local PDF`** ≤ 10 MB)
- **Selector de modo:** `Smart Search` (búsqueda libre) vs `Guided Route` (`Start → Goal`, ej. `Peru → Lake_Titicaca`).
- **Indicador honesto de conectividad y origen:** badge persistente `Online · Live Sources`, `Online · Cached Snapshot Fallback` o `Offline · Searching Local Library`.

### Módulo 2 — `Pack Planner` (AI Bundle Studio & RL Comparator)
- **Resumen ejecutivo del paquete optimizado por Q-Learning:** total de documentos, tamaño real medido (`KB`/`MB`), barra de presupuesto + espacio libre real del teléfono (`navigator.storage.estimate()`).
- **Comparador visual lado a lado (`Q-Learning RL` vs `Greedy Top-N`):** gráfica agrupada mostrando utilidad total, cobertura de subtemas (`5/5` vs `3/5`), diversidad de fuentes (`4/4` vs `3/4`) y bytes consumidos.
- **Vistas analíticas interactivas (tabs limpias):**
  1. `Bundle List`: tarjetas ordenadas con motivo dominante del modelo, fuente, idioma (`EN`/`ES`), tamaño en KB y acciones **`Pin as Essential`** / **`Exclude`** (que recalculan el presupuesto sin contaminar la métrica del modelo).
  2. `Knowledge Map (PCA 2D)`: scatter interactivo coloreado por cluster K-Means, diferenciando seleccionados por Q-Learning (★) vs descartados (●).
  3. `Topics & Hierarchy (NMF + Ward)`: barras de tópicos latentes NMF + árbol interactivo de subtemas jerárquicos.
- **Acción primaria:** **`Download Offline Pack`** con progreso por archivo y verificación SHA-256.

### Módulo 3 — `Library & Offline Reading Studio`
- **Biblioteca offline (`Library`):** lista de paquetes guardados con estado verificado (`Ready Offline ✓`, `Preparing`, `Partial`), fecha, versión del modelo que lo generó, peso total, botón **`Verify Integrity (SHA-256)`** y botón de eliminación con confirmación.
- **Lector editorial (`Reader`):**
  - Lectura sin distracciones (`max-w-prose`), controles de fuente (`A- / A+`), tema (`Light / Sepia / Dark`), atribución legal obligatoria (licencia CC BY-SA / arXiv / ALICIA Handle URL).
  - **Navegación consciente de conectividad:** cada enlace interno muestra explícitamente `Saved` (abre al instante offline) o `Requires Internet` (abre modal de confirmación con botón **`Save to Pending Queue`** y registra intento fallido si el usuario consintió telemetría).
  - **Panel de apuntes locales (`Study Notes`):** editor rápido guardado 100% en IndexedDB con exportación a `.md` (nunca sale del dispositivo).

### Módulo 4 — `Pending Queue & Privacy Settings`
- **Cola `Pending`:** lista deduplicada de documentos o consultas solicitadas durante la desconexión, con peso estimado y botón **`Download All Now`** habilitado automáticamente al recuperar red (acción separada de sincronizar telemetría).
- **Ajustes (`Settings`):**
  - Medidor visual de almacenamiento del dispositivo + botón `Request Persistent Storage`.
  - **Privacidad estricta:** interruptor `Share anonymized telemetry to improve Quipu` **apagado por defecto** (`OFF`). Al apagarlo se purga inmediatamente la cola local de eventos pendientes.
  - Botón `Sync Telemetry Now` (solo visible si está activado, mostrando el lote exacto enviado y respuesta idempotente del servidor).
  - Tarjeta de versiones locales: `App Version`, `Active Local Model`, `Fallback Model` y `Catalog Version`.

### Módulo 5 — `Admin MLOps Console` (`/admin`, protegida por `X-Admin-Key`)
- **Cabecera de entorno:** etiqueta fija (`Demo` / `Pilot` / `Production`), versión Champion activa, versión previa recuperable y estado de última sincronización.
- **Pestaña 1 — `Telemetry & Quarantine`:** contadores reales (`Received`, `Accepted`, `Duplicates Blocked`, `Rule Excluded`, `Isolation Forest Quarantined`), gráfica de distribución de scores de Isolation Forest y tabla agregada de causas de exclusión.
- **Pestaña 2 — `Champion vs Challenger`:** Forest Plot de **IC 95% Bootstrap Pareado (2,000)** + prueba de **McNemar ($p$-value)** + tabla por cuartiles temporales + veredicto automático (`BLOCK`, `WAIT`, `REJECT`, `PROPOSE_PILOT`) con explicación textual clara.
- **Pestaña 3 — `Model Registry & Rollback`:** tabla inmutable de releases (`v1.0.0`, candidatos, rechazados), hiperparámetros (curva K-Means Silhouette/DB + métricas BEIR/SciFact), SHA-256 de artefactos y botón **`Rollback to Stable`** con motivo obligatorio guardado en `admin_audit_log`.
- **Pestaña 4 — `Pipelines & Live Chaos Tests`:** estado de los 4 workflows de GitHub Actions y controles de laboratorio controlado (en entorno `demo`): **`Run CT with Clean Batch`** y **`Run CT with 20x Poisoned Batch`** para demostrar en vivo cómo el sistema bloquea la contaminación.

---

## 3. Criterios objetivos de aceptación del producto (Definition of Done)

1. **Prueba de desconexión total:** En teléfono real y en test automatizado Playwright (`setOffline(true)`), tras descargar un paquete, cerrar por completo la app/navegador y reabrir sin Wi-Fi ni datos, el 100% de los documentos esenciales y del paquete abren en <300 ms, los apuntes persisten y un enlace ausente se guarda en `Pending`.
2. **Prueba de integridad:** Alterar deliberadamente un byte en IndexedDB hace que `Verify Integrity` detecte el fallo de hash SHA-256 sin mostrar contenido corrupto como válido.
3. **Prueba de idioma:** 0 cadenas de interfaz principal en español (toda la UI en inglés); los documentos de ALICIA en español se presentan limpiamente con insignia `ES`.
4. **Prueba de rigor ML:** `pytest` verifica `NDCG@5 >= 0.55` en BEIR/SciFact, `ROC-AUC >= 0.98` en Isolation Forest Quarantine Gate, cobertura temática de Q-Learning `>= Greedy` en benchmarks controlados y rechazo determinístico del lote 20× duplicado.
5. **Prueba de CI/CD/CT en nube:** URL HTTPS pública activa (Vercel + Azure Container Apps + Supabase `sa-east-1`), QR funcional y evidencias reales de ejecución verde en GitHub Actions.
