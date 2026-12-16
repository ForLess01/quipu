# 16 — Cuotas de Despliegue, Versiones de Referencia y Scorecard de Métricas ML

> **Decisión:** El scorecard distingue umbrales exigidos de resultados históricos. El [documento 17](17_ESTRATEGIA_PRUEBAS_Y_CRITERIOS_FILTRO.md) define las pruebas y el orden de promoción. Las versiones de referencia no constituyen un entorno fijado mientras no existan los *lockfiles*.

---

## 1. Rate Limits y Cuotas Verificadas de Despliegue (Diciembre 2026)

| Plataforma | Plan | Límites y Cuotas Verificadas | Comportamiento al agotar cuota | Mitigación en Quipu |
|---|---|---|---|---|
| **Vercel** (`forless01`) | Hobby (No comercial / académico) | **100 GB/mes** transferencia, **1,000,000** CDN reqs/mes, **1,000,000** invocaciones, build máx. 45 min (2 vCPU / 8 GB RAM) | Pausa hasta el ciclo siguiente (sin cargos sorpresa) | Servir solo la **PWA estática** (sin Serverless Functions); el Service Worker cachea el App Shell en el dispositivo reduciendo tráfico CDN >80% |
| **Azure Container Apps** (`Azure for Students`) | Consumption (Serverless) | Grant mensual **siempre gratis**: **180,000 vCPU-s**, **360,000 GiB-s**, **2,000,000 HTTP reqs/mes** | Cobra consumo excedente contra crédito estudiantil si supera el grant | `minReplicas: 0` por defecto (0 costo inactivo); subir a `minReplicas: 1` (0.5 vCPU, 1 GiB) solo durante las 2 h de sustentación (~3,600 vCPU-s = 2% del grant gratis!) |
| **Supabase** (`sa-east-1`) | Free Tier (2 proyectos activos máx.) | **500 MB** PostgreSQL, **5 GB/mes** egreso, **50,000 MAU**, pausa automática tras **7 días** sin actividad | Pausa reversible tras 7 días idle | Usamos el **2.º cupo libre activo** en `sa-east-1` (São Paulo, menor latencia a Perú); `monitoring.yml` mantiene actividad en ventana de evaluación |
| **GitHub Actions + GHCR** (`ForLess01/quipu`) | **Repositorio Público** | **Minutos Linux ilimitados y gratuitos**, artefactos **500 MB**, caché **10 GB/repo**; **`ghcr.io` imágenes públicas 100% gratis sin rate limit de pull** | Sin límites de pull (a diferencia de Docker Hub) | Mantener el repo público (cumple también auditoría de código de la docente) y publicar la imagen `linux/amd64` en `ghcr.io/forless01/quipu-backend` |

---

## 2. Versiones de referencia del stack (inventario del 15-Dic-2026)

> **Regla de reproducibilidad:** No hay `uv.lock` ni `pnpm-lock.yaml` en el repositorio al documentar esta revisión. Las tablas conservan versiones registradas en el inventario, no versiones instaladas, compatibles o verificadas en CI. Al inicializar cada paquete, declarar rangos compatibles con los runtimes propuestos (Python 3.11 / Node 24), resolver con `uv` y `pnpm`, guardar los *lockfiles* y verificar la instalación congelada en CI. Comprobar compatibilidad y wheels en el entorno objetivo antes de fijar versiones.

### 2.1 Backend (`backend/pyproject.toml` — Python 3.11 + `uv`)
| Paquete | Versión anotada (15-Dic-2026) | Rol |
|---|---:|---|
| `fastapi` | `0.168.1` | Framework API REST asíncrono |
| `uvicorn` | `0.57.0` | Servidor ASGI de producción |
| `pydantic` / `pydantic-settings` | `2.14.4` / `2.16.4` | Contratos tipados y configuración por entorno |
| `httpx` | `0.29.0` | Cliente HTTP asíncrono con timeouts y rate limiting |
| `scikit-learn` | `1.10.0` | TF-IDF, TruncatedSVD, NMF, K-Means, Ward, Isolation Forest |
| `numpy` / `scipy` | `2.5.5` / `1.18.1` | Cálculo matricial BM25, bootstrap pareado, McNemar |
| `pandas` / `pyarrow` | `3.1.2` / `26.0.1` | Feature Store columnar en Parquet |
| `pypdf` | `7.4.0` | Extracción de PDFs de curso con carga explícita y autorización editorial (≤ 10 MB) |
| `psycopg[binary]` | `3.3.10` | Conector PostgreSQL 17 (Supabase) + fallback SQLite |
| `joblib` | `1.6.0` | Serialización inmutable de modelos en Registry |
| `pytest` / `pytest-asyncio` / `ruff` | `9.2.0` / `1.5.0` / `0.17.7` | Suite de pruebas automatizadas y linting en CI |

### 2.2 Frontend PWA (`frontend/package.json` — Node 24 + `pnpm`)
| Paquete | Versión anotada (15-Dic-2026) | Rol |
|---|---:|---|
| `react` / `react-dom` | `19.3.1` | UI reactiva |
| `vite` | `8.4.4` | Bundler rápido *(verificar peerDep con `vite-plugin-pwa` al instalar)* |
| `typescript` | `7.0.2` *(o `5.x` si peerDep lo exige)* | Tipado estricto |
| `tailwindcss` / `@tailwindcss/vite` | `4.3.5` | Design tokens Quipu #10 y responsive mobile-first |
| `vite-plugin-pwa` | `2.0.0` | Service Worker Workbox y manifiesto instalable |
| `react-router-dom` | `7.18.7` | Enrutamiento Student + `/admin` |
| `idb` | `8.0.4` | Persistencia atómica IndexedDB (`offgrid_db_v1`) |
| `recharts` | `3.11.3` | Gráficas ML/MLOps; peso del bundle final por medir |
| `lucide-react` | `1.92.0` | Iconografía limpia accesible |
| `@playwright/test` | `1.66.0` | Tests E2E reales con `context.setOffline(true)` |

---

## 3. Scorecard Oficial de Evaluación de Modelos (Criterios de Aprobación)

El scorecard especifica lo que **deberán verificar CI/CT**. Un valor registrado en un reporte de semilla no equivale a una compuerta ejecutada, ni un ensayo retrospectivo equivale a una evaluación independiente de producción.

| Familia / Modelo | Dataset / Benchmark de evaluación | Métricas evaluadas | Baseline | Evidencia disponible | Umbral mínimo de CI / Promoción |
|---|---|---|---|---|---|
| **1. Recuperación Académica (`Quipu Hybrid`: `0.80 BM25 + 0.15 TF-IDF + 0.05 SVD`)** | **BEIR / SciFact** (`300`q EN) + **NanoSCIDOCS saneado** (`50`q EN/ES CS) + **MESSIRVE/pe** (muestra determinista de `500` consultas Perú ES) | `NDCG@5`, `MRR@5`, `Recall@10` | TF-IDF: `0.5670` (SciFact) · `0.2684` (CS ES) · `0.4868` (Perú ES) | [Auditoría previa](datasets/07_auditoria_calidad_y_beir_scifact.md): **`0.6443`** (SciFact) · **`0.2820`** (CS ES, supera BM25) · **`0.5686`** (Perú ES, `500`q) | **`SciFact NDCG@5 >= 0.55`** y superar a TF-IDF en NDCG@5 en los tres benchmarks; `MRR@5(Hybrid) >= MRR@5(BM25)` en `NanoSCIDOCS_es` |
| **2. Reducción y Tópicos (`TruncatedSVD` sin centrar + `NMF`)** | Corpus bilingüe multifuente (EN + ES) | Varianza explicada SVD, error Frobenius NMF, stopwords en top-4 términos; no confundir TruncatedSVD con PCA centrado | Sin stopwords (riesgo de agrupar por idioma) | Tópicos reportados históricamente (ej. `bahía interior, puno`) | **0 stopwords EN o ES** en top-4 por tópico, convergencia finita y **$W,H \ge 0$** |
| **3. Clustering (`K-Means` + `Ward Jerárquico`)** | Wikispeedia (`4,598` artículos) + consulta multi-fuente con `K ∈ {3,4,5}` | `Silhouette Score` (↑), `Davies-Bouldin` (↓) | `k=5` (`Sil=0.629`, `DB=1.096`, histórico) | [Ensayo no recuperado](07_ARQUITECTURA_ML_Y_BENCHMARKS.md): `k=20`, `Sil=0.9573`, `DB=0.1670`; vivo `0.25–0.36` | Wikispeedia `Sil >= 0.90`; auto-`K` elige máx. Silhouette y Ward genera árbol válido con todos los documentos |
| **4. Detección de Anomalías (`Isolation Forest` Quarantine Gate)** | **Wikispeedia sesiones humanas reales** (`300` train / `200` held-out + `40` ataques replay/bot/forjados), `contamination=0.01`, `log1p` del tiempo de lectura con tope previo de `180 s` | `ROC-AUC`, `PR-AUC`, recall de ataques, tasa de falsos positivos | Sin cuarentena (acepta lotes contaminados) | [Reporte de calidad](../data/feature_store/DATA_QUALITY_REPORT.json): **`ROC-AUC = 0.9984`**, **`PR-AUC = 0.9918`**, **`40/40` bloqueadas**, **`4/200` FP (`2.0%`)** | **`ROC-AUC >= 0.98`**, recall `>= 95%`, FP `<= 2%` |
| **5. Empaquetado Predictivo (`Q-Learning MDP`)** | Cinco temas curados × presupuestos `20 KB`, `40 KB`, `100 KB` | Utilidad, cobertura de temas, diversidad de fuentes, bytes, duplicados y latencia | Greedy Top-N | [Ensayo no recuperado](10_METODOS_CRITERIOS_Y_TEMAS_DEMO.md): `5/5` temas reportados en cinco consultas; utilidad `+3.4%` a `+15.9%` en los casos con ganancia, no en los cinco ni en toda la matriz de presupuestos | En los cinco dominios y los tres presupuestos: cobertura `>= Greedy`, `bytes_used <= budget_bytes`, cero duplicados y planificación `< 500 ms` |
| **6. Navegación en Grafo (`Wikispeedia Champion–Challenger`)** | Split retrospectivo (`35,406 / 7,535 / 7,549`); promoción requiere una ventana nueva | `Top-5`, IC 95% bootstrap pareado (`2,000`), McNemar bilateral binomial exacta, peor cuartil, desperdicio de bytes | Anexo: `4,854/7,549` (`64.30%`) | Anexo reproducido: `4,921` (`166 / 99` → **`WAIT`**) y `4,815` (`278 / 317` → **`REJECT`**); sin IC ni $p$ del anexo | Aplicar en orden las ocho compuertas indicadas abajo |

**No mezclar corridas.** La corrida histórica no recuperada reportó `65.148%`, `166 / 102`, IC `[+0.437, +1.258]` pp y $p=0.000119$ por chi cuadrado corregido (`WAIT`); el lote duplicado reportó `63.783%`, `277 / 316` (`REJECT`). Estos valores no corresponden al anexo reproducido ni al protocolo actual de McNemar exacta.

**Champion–Challenger:** prevalece el [orden del documento 17, §3](17_ESTRATEGIA_PRUEBAS_Y_CRITERIOS_FILTRO.md). La cuarentena considera tanto la contaminación del lote como los tres límites del detector de anomalías de esta tabla. La evaluación automática puede proponer piloto; promover requiere evidencia posterior y autorización.

**Evitar fuga de test:** Elegir pesos, hiperparámetros y transformaciones aprendidas en entrenamiento/validación; evaluar una sola vez con el test reservado. Si un conjunto publicado ya influyó en esas decisiones, tratar su puntuación como retrospectiva y reservar otra ventana para confirmar. Ni la latencia (`~240 ms`) ni la RAM (`~170 MB`) de [la arquitectura](15_ARQUITECTURA_MODELO_ML_MLOPS.md) son mediciones de producción.
