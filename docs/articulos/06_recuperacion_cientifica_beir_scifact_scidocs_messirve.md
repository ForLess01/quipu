# Artículo 06 — Recuperación de Información Científica Híbrida y Benchmarks Objetivos (`BEIR`, `SciFact`, `SPECTER/SciDocs` y `MessIRve`)

## 1. Fichas bibliográficas verificadas

| Ref. | Título y Autores | Publicación / arXiv / DOI verificado | Licencia / Acceso |
|---|---|---|---|
| **A** | *BEIR: A Heterogeneous Benchmark for Zero-shot Evaluation of Information Retrieval Models* — Nandan Thakur, Nils Reimers, Andreas Rücklé, Abhishek Srivastava, Iryna Gurevych | *NeurIPS 2021 Datasets & Benchmarks* · arXiv: `https://arxiv.org/abs/2104.08663v4` (`cs.IR`) | Código/benchmark público `github.com/UKPLab/beir` |
| **B** | *Fact or Fiction: Verifying Scientific Claims* (`SciFact`) — David Wadden, Shanchuan Lin, Kyle Lo, Lucy Lu Wang, Madeleine van Zuylen, Arman Cohan, Hannaneh Hajishirzi | *EMNLP 2020* · arXiv: `https://arxiv.org/abs/2004.14974v6` (`cs.CL`) | Dataset público `github.com/allenai/scifact` (descargado en `data/raw/scifact/`) |
| **C** | *SPECTER: Document-level Representation Learning using Citation-informed Transformers* (`SciDocs`) — Arman Cohan, Sergey Feldman, Iz Beltagy, Doug Downey, Daniel S. Weld | *ACL 2020* · arXiv: `https://arxiv.org/abs/2004.07180v4` (`cs.CL`) | `SciDocs` es el benchmark original; `NanoSCIDOCS` es el derivado local evaluado, no el corpus del artículo. |
| **D** | *MessIRve: A Large-Scale Spanish Information Retrieval Dataset* — Francisco Valentini, Viviana Cotik, Damián Furman, Ivan Bercovich, Edgar Altszyler, Juan Manuel Pérez | [EMNLP 2025](https://aclanthology.org/2025.emnlp-main.1412/), pp. 27752–27769 · DOI: `10.18653/v1/2025.emnlp-main.1412` · arXiv: `https://arxiv.org/abs/2409.05994v2` | `CC BY-NC 4.0` (split `test` de la configuración `pe`, `data/raw/messirve_pe/`) |

**Relación directa con el Sílabo SIS320:** Evaluación cuantitativa rigurosa de modelos sobre datos históricos reales, procesamiento de lenguaje natural (CE5 del perfil de egresado) y optimización de hiperparámetros.

---

## 2. Hallazgos científicos clave verificados

### 2.1 Por qué BM25 sigue siendo formidable fuera de distribución (`BEIR`, Thakur et al., 2021)
- Al evaluar 10 arquitecturas líderes (léxicas, dispersas, densas neuronales y *re-rankers*) sobre **18 datasets heterogéneos** en régimen *zero-shot*, BEIR reveló una conclusión contraintuitiva fundamental:
  - **Okapi BM25** es un baseline extraordinariamente robusto en dominios especializados (ciencia, medicina, ingeniería) donde aparecen términos técnicos raros.
  - En los experimentos del artículo, varios *bi-encoders* sin ajuste al dominio perdieron rendimiento fuera de distribución. Los *re-rankers* tipo cross-encoder tendieron a rendir mejor, a mayor coste computacional.

### 2.2 Evaluación científica especializada (`SciFact` y `SciDocs`)
- **SciFact** (Wadden et al., 2020) aporta `5,183` resúmenes científicos y juicios expertos de evidencia (`qrels`), demostrando que la adaptación a texto científico es crítica frente a corpus genéricos.
- **SPECTER / SciDocs** (Cohan et al., 2020) introduce un benchmark multidisciplinario de artículos de Ciencias de la Computación e Ingeniería evaluando similitud documental y recomendación científica.

### 2.3 Por qué los benchmarks traducidos no bastan para el español (`MessIRve`, Valentini et al., 2024/2025)
- **MessIRve** recopila casi **700,000 consultas en español** procedentes del autocompletado de Google por región y las asocia a documentos de Wikipedia. No son registros de búsqueda de estudiantes de Quipu. El split peruano aporta `5,458` consultas únicas y `3,784` pasajes únicos: hay un pasaje de referencia por fila, y distintas consultas pueden compartirlo.
- La [auditoría de datos](../datasets/07_auditoria_calidad_y_beir_scifact.md) distingue las `355` filas marcadas en español de NanoSCIDOCS (`LLM/JSTOR`, antes de limpiar) de las `3` marcas de artefactos LLM informadas para MessIRve Perú. No corresponde afirmar que MessIRve no tiene artefactos ni usar el porcentaje de pasajes cortos como medida de limpieza general.

---

## 3. Aplicación directa en `Quipu`

| Decisión de diseño en `Quipu` | Alcance de los resultados informados |
|---|---|
| **`Quipu Hybrid` (`0.80 BM25 + 0.15 TF-IDF + 0.05 SVD`)** | El universo de referencia es de **`5,808` consultas** (`300` SciFact test + `50` NanoSCIDOCS bilingües + `5,458` MessIRve Perú). La [comparación informada](../datasets/07_auditoria_calidad_y_beir_scifact.md) usa **`300` / `50` EN y las mismas `50` ES / `500`**, respectivamente: `900` evaluaciones consulta–variante, no `5,808` consultas evaluadas. |
| **Comparación con los baselines** | El híbrido supera a TF-IDF en las cuatro variantes. Frente a BM25, supera en NanoSCIDOCS EN (`0.3141`) y ES (`0.2820`), queda casi igual en SciFact (`0.6443` vs. `0.6444`) y por debajo en MessIRve Perú (`0.5686` vs. `0.5781`). Son diferencias descriptivas en `NDCG@5`, no pruebas de significancia. |
| **Uso previsto** | Los resultados sirven para seleccionar una arquitectura ligera de recuperación. No acreditan latencia en producción ni autorización para enviar texto libre: la consulta libre es local y el servidor recibe solo un `topic_id` de los cinco temas curados. |

---

## 4. Otros proyectos derivables con los conocimientos de SIS320

1. **Buscador semántico jurídico-normativo para gobiernos locales (Perú):** Combinar `BM25 + TF-IDF + SVD` sobre ordenanzas municipales y resoluciones en español peruano evaluado con `NDCG@5` y `MRR@5`.
2. **Verificador de fuentes para trabajos de tesis universitarios:** Adaptar el flujo de `SciFact` (recuperación de abstracts + evidencia) para contrastar citas bibliográficas contra repositorios abiertos (`arXiv`, `LA Referencia`, `DOAJ`).
3. **Motor de búsqueda offline para manuales técnicos agrícolas o de salud rural:** Empaquetar guías técnicas locales en español y quechua/aimara con índice léxico-latente ligero ejecutable directamente en teléfonos de gama baja.

---

## 5. Defensa ante el jurado

- **Pregunta probable:** *¿Por qué no usaron embeddings de Transformers o un LLM para el buscador si están de moda?*
- **Respuesta técnica:** BEIR muestra que BM25 es un baseline sólido. El híbrido conserva esa señal léxica y agrega una señal latente pequeña sin requerir un encoder de Transformers. La comparación informada supera a TF-IDF, pero no a BM25 en todos los corpus; la alternativa más simple debe seguir en el benchmark.
