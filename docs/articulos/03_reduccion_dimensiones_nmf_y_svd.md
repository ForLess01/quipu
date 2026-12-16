# Artículo 03 — Reducción de Dimensiones y Descubrimiento de Tópicos Interpretables (`NMF`, `PCA` y `TruncatedSVD`)

## 1. Fichas bibliográficas verificadas

| Ref. | Título y Autores | Publicación / arXiv / DOI verificado | Licencia / Acceso |
|---|---|---|---|
| **A** | *Learning the parts of objects by non-negative matrix factorization* — Daniel D. Lee y H. Sebastian Seung | *Nature*, Vol. 401, pp. 788–791, 1999 · DOI: `https://doi.org/10.1038/44565` | Nature (artículo fundacional de NMF) |
| **B** | *The Why and How of Nonnegative Matrix Factorization* — Nicolas Gillis | arXiv: `https://arxiv.org/abs/1401.5226v2` (`stat.ML`, 2014) | Preprint arXiv (verificar licencia en registro oficial) |

**Relación directa con el Sílabo SIS320:** **Unidad 2 — Semana 12** (*Reducción de dimensiones: PCA y NMF*, Actividad 05: *Linkage, PCA y NMF*).

---

## 2. Fundamentos matemáticos y hallazgos clave

### 2.1 Qué matriz reduce cada método
Dada una matriz no negativa de documentos-términos $X \in \mathbb{R}_{\ge 0}^{m \times n}$ (por ejemplo, TF-IDF), los tres métodos reducen la dimensión, pero no optimizan el mismo problema:

- **PCA** obtiene componentes ortogonales de la matriz centrada $X - \mathbf{1}\mu^\top$, donde $\mu$ es el vector de medias por término. Sus componentes maximizan la varianza proyectada; pueden obtenerse mediante SVD de esa matriz centrada.
- **SVD truncada (`TruncatedSVD`, o LSA sobre TF-IDF)** actúa directamente sobre $X$, **sin centrar**. La SVD truncada exacta da la mejor aproximación de rango $r$ en norma de Frobenius (Eckart–Young); un cálculo numérico puede aproximarla. Al igual que en PCA, los pesos pueden tener ambos signos y no son contribuciones aditivas a tópicos.
- **NMF** (Lee & Seung, 1999; Gillis, 2014) aproxima $X \approx WH$ con $W \in \mathbb{R}_{\ge 0}^{m \times r}$ y $H \in \mathbb{R}_{\ge 0}^{r \times n}$. Cada documento se reconstruye como una **combinación aditiva**:
  $$\min_{W \ge 0,\, H \ge 0} \frac{1}{2} \|X - W H\|_F^2$$
  En minería de textos, las filas de $H$ pueden interpretarse como patrones de términos y las de $W$ como sus pesos por documento; la no negatividad no garantiza por sí sola dispersión ni tópicos coherentes.

### 2.2 El "cómo" computacional (Gillis, 2014)
- Aunque resolver NMF exacto es **NP-duro** en general, se pueden obtener aproximaciones con métodos iterativos como *Multiplicative Updates*, *Alternating Nonnegative Least Squares* y descenso por coordenadas. El tiempo y la calidad dependen de los datos y la inicialización.
- Gillis también analiza **near-separable NMF**, donde hay algoritmos eficientes bajo hipótesis adicionales, como disponer de términos «ancla» suficientemente distintivos y ruido acotado.

---

## 3. Aplicación directa en `Quipu`

| Técnica | Diseño previsto y evidencia informada en `Quipu` |
|---|---|
| **`NMF` (`init="nndsvda"`, $r \in [3,5]$)** | Genera los **subtemas interpretables en lenguaje humano** que etiquetan cada grupo de documentos descargados (por ejemplo, en *Lake Titicaca water quality*: `bahía interior / puno`, `eutrophication / nutrients`, `heavy metals / sediments`). Exige **0 stopwords** en el top-4 de palabras clave mediante diccionario bilingüe `EN + ES`. |
| **`TruncatedSVD` sobre TF-IDF sin centrar** | Se especifica como señal latente auxiliar del híbrido (`peso 0.05`) y como proyección **2D** para el mapa del `AI Inspector`. Reportar la varianza capturada no convierte la proyección en PCA. |
| **Lección del benchmark histórico** | En la [primera comparación informada de SciFact](../datasets/07_auditoria_calidad_y_beir_scifact.md#21-beir--scifact-benchmark-de-recuperación-científica), SVD sola obtuvo `NDCG@5 = 0.3371` frente a BM25 `0.5531` en esa misma corrida. BM25 `0.6444` pertenece a la evaluación posterior y no debe cruzarse con la primera cifra. |

---

## 4. Otros proyectos derivables con los conocimientos de SIS320

1. **Descubrimiento de temas en encuestas abiertas y reclamos ciudadanos (municipalidades/universidades):** Aplicar `TF-IDF + NMF` para extraer automáticamente las 5–8 problemáticas recurrentes de miles de comentarios ciudadanos sin lectura manual.
2. **Compresión espectral y clasificación de imágenes satelitales del Altiplano:** Como señala Gillis (2014) en imágenes hiperespectrales, `NMF` descompone píxeles en firmas físicas puras (agua, totora, suelo agrícola, nieve) porque la reflectancia es estrictamente no negativa.
3. **Sistemas de recomendación explicables de cursos o libros:** Factorizar la matriz usuario-recurso con `NMF` para explicar cada recomendación por factores latentes positivos ("afinidad con estadística aplicada e ingeniería de software").

---

## 5. Defensa ante el jurado

- **Pregunta probable:** *¿Por qué utilizan `TruncatedSVD` en lugar de `PCA` estándar sobre la matriz TF-IDF?*
- **Respuesta técnica:** Porque el centrado explícito de PCA densificaría típicamente TF-IDF. **`TruncatedSVD`** puede operar sobre la matriz dispersa sin ese paso, con un problema matemático distinto. **`NMF`** se usa cuando interesa interpretar los tópicos como combinaciones de términos no negativos.
