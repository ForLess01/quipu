# Artículo 04 — Detección de Anomalías con `Isolation Forest`, `Extended Isolation Forest` y Discriminación Conductual de Bots

## 1. Fichas bibliográficas verificadas

| Ref. | Título y Autores | Publicación / arXiv / DOI verificado | Licencia / Acceso |
|---|---|---|---|
| **A** | *Isolation Forest* — Fei Tony Liu, Kai Ming Ting, Zhi-Hua Zhou | *IEEE ICDM 2008*, pp. 413–422 · DOI: `https://doi.org/10.1109/ICDM.2008.17` | IEEE Xplore (paper fundacional de Isolation Forest) |
| **B** | *Extended Isolation Forest* — Sahand Hariri, Matias Carrasco Kind, Robert J. Brunner | *IEEE TKDE* · DOI: `https://doi.org/10.1109/TKDE.2019.2947676` · arXiv: `https://arxiv.org/abs/1811.02141v3` (`cs.LG`) | Preprint arXiv (verificar licencia en registro oficial) |
| **C** | *BOTracle: A framework for Discriminating Bots and Humans* — Jan Kadel, August See, Ritwik Sinha, Mathias Fischer | arXiv: `https://arxiv.org/abs/2412.02266v1` (`cs.LG`, 2024) | Preprint arXiv (verificar licencia en registro oficial) |

**Relación directa con el Sílabo SIS320:** **Unidad 2 — Semana 13** (*Detección de anomalías: valores atípicos univariante, Isolation Forest y KNN para detección de anomalías*).

---

## 2. Fundamentos matemáticos y hallazgos verificados

### 2.1 Aislamiento explícito frente a perfilamiento normal (Liu, Ting & Zhou, 2008)
- En lugar de estimar distancias a vecinos o densidades, **Isolation Forest** parte de la hipótesis de que muchas anomalías son **escasas** y **distintas** y, por tanto, más fáciles de aislar.
- Al particionar recursivamente los datos con cortes aleatorios (*iTrees* entrenados sobre submuestras pequeñas $\psi = 256$), los puntos anómalos quedan aislados mucho más cerca de la raíz (menor longitud de camino $h(x)$).
- El puntaje de anomalía normalizado se define como:
  $$s(x, n) = 2^{-\frac{E[h(x)]}{c(n)}}, \qquad c(n) = 2 H(n-1) - \frac{2(n-1)}{n}$$
  donde $s \to 1$ indica mayor anomalía y $s$ cercano a $0.5$ no establece por sí solo si una observación es normal. Con $t$ árboles sobre submuestras de tamaño $\psi$, el coste esperado de entrenamiento es $O(t\psi\log\psi)$ y el de puntuar una observación es $O(t\log\psi)$ con profundidad acotada.

### 2.2 Sesgos de cortes axiales y escalado de características (Hariri et al., 2018)
- Hariri et al. demuestran que el Isolation Forest estándar corta siempre paralelo a los ejes coordenados, lo que puede generar artefactos ("zonas fantasma") en los mapas de calor de anomalía y mayor varianza en curvas de nivel; proponen cortes con hiperplanos aleatorios (*Extended Isolation Forest*) manteniendo la misma velocidad de convergencia.
- **Lección práctica para Quipu:** Transformar variables asimétricas puede reducir falsos positivos en observaciones extremas pero benignas. El efecto se comprueba en la muestra de evaluación, no se asume como garantía.

### 2.3 Detección conductual sin IP ni huellas invasivas (`BOTracle`, Kadel et al., 2024)
- Los bots modernos usan navegadores reales y falsifican cabeceras técnicas (`User-Agent`, tamaño de ventana, IP).
- `BOTracle` motiva estudiar señales conductuales de navegación. Sus métricas no son una medida del detector de Quipu, ni acreditan su rendimiento sin IP.

---

## 3. Aplicación directa en `Quipu`

| Principio de los artículos | Diseño previsto y evidencia informada en `Quipu` |
|---|---|
| **Privacidad y señales conductuales** | El diseño prevé telemetría opt-in y rasgos agregados por sesión, sin IP, GPS, texto libre ni notas en los datos enviados. Para la evaluación histórica se usó el identificador seudonimizado ya presente en Wikispeedia; no es un campo de telemetría de Quipu. |
| **Evaluación histórica, no ejecución de CI** | De `6,883` agrupaciones históricas, se usaron `300` para entrenar y `200` humanas retenidas para evaluar, más `40` sesiones de ataque simuladas (repetición, automatización y aristas forjadas). Se informó `7.5%` de falsos positivos con tiempo de lectura crudo. La configuración con `log1p`, tope de `180 s/paso` y `contamination=0.01` informó **`ROC-AUC = 0.9984`**, **`PR-AUC = 0.9918`**, **`40/40` ataques de prueba bloqueados** y **`4/200` (`2.0%`) FP**, según el [reporte de calidad](../../data/feature_store/DATA_QUALITY_REPORT.json) y el [scorecard](../16_METRICAS_EVALUACION_Y_VERSIONES_STACK.md). |
| **Contaminación frente a falsos positivos** | `contamination=0.01` calibra el umbral de decisión a partir de las puntuaciones de entrenamiento. No mide la proporción real de ataques ni garantiza `1%` de falsos positivos: ese valor se mide en humanos fuera del entrenamiento y aquí fue `2.0%`. |
| **Defensa en profundidad** | La especificación combina deduplicación por `event_id`, cuarentena estadística y Champion–Challenger. Son controles complementarios, no una garantía de que se detecte todo lote anómalo. |

---

## 4. Otros proyectos derivables con los conocimientos de SIS320

1. **Detección de fraude en transacciones financieras / pagos móviles:** Entrenar `Isolation Forest` y `KNN` de anomalías sobre frecuencia, montos transformados (`log1p`) y saltos temporales de transferencias sin depender de fraudes previamente etiquetados.
2. **Monitoreo de fallas en sensores climáticos o fotovoltaicos (Altiplano):** Detectar lecturas corruptas de estaciones meteorológicas o caídas anómalas de paneles solares antes de que contaminen modelos de predicción de heladas.
3. **Detección de intrusiones y scraping abusivo en portales universitarios:** Proteger repositorios académicos (DSpace/OAI-PMH) identificando sesiones automatizadas por cadencia y tasas de error 404 sin bloquear a estudiantes reales con retos agresivos.

---

## 5. Defensa ante el jurado

- **Pregunta probable:** *¿Por qué eligieron `Isolation Forest` en lugar de `KNN` o reglas fijas `if/else` para filtrar telemetría mala?*
- **Respuesta técnica:** Las reglas deterministas son útiles para duplicados e inconsistencias conocidas. Isolation Forest complementa esas reglas al puntuar combinaciones multivariantes sin etiquetas de ataque durante el entrenamiento. El resultado informado corresponde a `40` ataques simulados y `200` agrupaciones humanas retenidas; no estima la eficacia frente a todos los ataques o lectores futuros.
