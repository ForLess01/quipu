# Artículo 02 — Clustering Particionado, Jerárquico y Escalable en Colecciones Documentales (`K-Means`, `SGD`, `HAC` y `Algoritmos Genéticos`)

## 1. Fichas bibliográficas verificadas

| Ref. | Título y Autores | Publicación / arXiv / DOI verificado | Licencia / Acceso |
|---|---|---|---|
| **A** | *Web-Scale K-Means Clustering* — D. Sculley (Google) | *WWW '10*, pp. 1177–1178, 2010 · DOI: `https://doi.org/10.1145/1772690.1772862` | ACM DL (referencia clásica de Mini-Batch / SGD K-Means) |
| **B** | *Efficient Big Text Data Clustering Algorithms using Hadoop and Spark* — Sergios Gerakidis, Sofia Megarchioti, Basilis Mamalis | *IJCA* Vol. 174, No. 15, pp. 13–21, 2021 · arXiv: `https://arxiv.org/abs/2112.00200v1` (`cs.DC`) | Preprint arXiv (verificar licencia en registro oficial) |
| **C** | *Cluster-Based Information Retrieval by using (K-means)- Hierarchical Parallel Genetic Algorithms Approach* — Sarah Hussein Toman, Mohammed Hamzah Abed, Zinah Hussein Toman | arXiv: `https://arxiv.org/abs/2008.00150v1` (`cs.AI`, 2020) | Preprint arXiv (verificar licencia en registro oficial) |

**Relación directa con el Sílabo SIS320:**
- **Unidad 1 (Semanas 2–3):** *Algoritmos genéticos e inteligencia de enjambre* (conectado directamente por Toman et al., 2020).
- **Unidad 2 (Semanas 10–11):** *Agrupamiento particionado, jerárquico y densidad; K-Means y gradiente descendiente estocástico (SGD)*.

---

## 2. Fundamentos y hallazgos verificados

### 2.1 Por qué combinar K-Means + Clustering Jerárquico (Gerakidis et al., 2021)
- **Compromiso clásico:** **K-Means** (Lloyd) cuesta $O(n \cdot k \cdot d \cdot i)$, depende de la inicialización y exige fijar $k$ para cada ajuste. El **agrupamiento jerárquico aglomerativo (HAC)** ofrece un dendrograma, no una garantía de mayor precisión; su coste depende del criterio de enlace y de la implementación.
- **Solución híbrida (*Buckshot*):** Ejecutar clustering jerárquico sobre una muestra acotada para descubrir centroides iniciales estables y luego asignar el corpus restante con K-Means en muy pocas iteraciones, logrando calidad competitiva con reducción drástica de tiempo de cómputo.

### 2.2 K-Means con Gradiente Descendiente Estocástico — Mini-Batch K-Means (Sculley, 2010)
- En colecciones de texto dispersas (TF-IDF con decenas de miles de términos), el algoritmo clásico de Lloyd recalcula distancias sobre todo el corpus en cada paso.
- Sculley formula la actualización de centroides mediante pasos de **descenso de gradiente estocástico (SGD)** por mini-lotes: $c \leftarrow (1 - \eta) c + \eta x$, reduciendo órdenes de magnitud el costo computacional con pérdida mínima de inercia (y preservando dispersión con proyección $L_1$).

### 2.3 Recuperación basada en Clusters + Algoritmos Genéticos (Toman et al., 2020)
- Toman et al. informan mejoras de precisión al restringir la búsqueda a grupos afines a la consulta en sus colecciones de prueba. Es un antecedente de recuperación por agrupamiento, no evidencia de que Quipu deba restringir el ranking a un grupo.

---

## 3. Aplicación directa en `Quipu`

| Principio de los artículos | Diseño previsto y evidencia informada en `Quipu` |
|---|---|
| **Selección automática de $K$** | La especificación evalúa $k \in \{3,4,5\}$ en los conjuntos de los cinco temas curados. Para `4,598` artículos categorizados de Wikispeedia, el [scorecard](../16_METRICAS_EVALUACION_Y_VERSIONES_STACK.md) informa que el mejor valor evaluado fue **`k = 20`** (`Silhouette = 0.9573`, `Davies-Bouldin = 0.1670`); no es un óptimo universal. |
| **Dualidad K-Means + Ward Jerárquico** | **K-Means** define los subtemas discretos que alimentan el estado de cobertura del agente **Q-Learning** (para evitar descargar 5 artículos repetitivos del mismo subtema); **Ward Linkage** construye el árbol jerárquico de temas y subtemas visible en `AI Inspector`. |
| **Límite de la evidencia de navegación** | Una prueba previa sobre Wikispeedia informó `1,720` frente a `1,723` aciertos a dos clics sin mejora al usar K-Means sin coocurrencia. El rol previsto de K-Means es la diversificación del paquete offline, no elevar por sí solo el acierto de navegación. |

---

## 4. Otros proyectos derivables con los conocimientos de SIS320

1. **Segmentación inteligente de tesis de la UNA Puno:** Aplicar `Mini-Batch K-Means` + `Ward` sobre resúmenes de ALICIA/LA Referencia para descubrir líneas de investigación emergentes por facultad y detectar temas saturados vs vacíos de investigación.
2. **Agrupamiento de perfiles productivos agrícolas del Altiplano:** Combinar `K-Means` y `DBSCAN` sobre datos climáticos y de parcelas de quinua/papa para identificar microzonas de riesgo de heladas y detectar parcelas atípicas.
3. **Motor de triaje automático de tickets de soporte TI:** Clusterizar incidentes históricos con TF-IDF + `K-Means` + dendrograma jerárquico para generar categorías de base de conocimiento sin etiquetado manual previo.

---

## 5. Defensa ante el jurado

- **Pregunta probable:** *¿Por qué usan K-Means y Clustering Jerárquico Ward a la vez si ambos agrupan documentos?*
- **Respuesta técnica:** Resuelven tareas complementarias. **K-Means** da una partición plana ($K$ grupos seleccionados por Silhouette) con hasta $2^K$ máscaras de cobertura, que son solo una parte del estado de Q-Learning. **Ward** muestra los niveles de agrupamiento en un dendrograma para el `AI Inspector`.
