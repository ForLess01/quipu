# Biblioteca Científica de Referencia — `Quipu` y Asignatura SIS320

> **Propósito:** Reunir **22 registros bibliográficos** en ocho fichas temáticas: **21 trabajos** (artículos o preprints) y **1 libro** (*Designing Machine Learning Systems*, Chip Huyen). Un preprint y su versión publicada se cuentan como un solo trabajo. La selección vincula el diseño de **Quipu** con **SIS320 Aprendizaje de Máquina** (UNA Puno, Unidades 1 y 2).

> [!NOTE]
> **Cómo leer las fichas:** Las citas identifican antecedentes; los resultados de Quipu se atribuyen a las auditorías y al [scorecard](../16_METRICAS_EVALUACION_Y_VERSIONES_STACK.md). El diseño de producto y sus criterios de aceptación no acreditan implementación, despliegue ni aprobación de CI. Compruebe la licencia de cada referencia antes de redistribuir su texto completo.

---

## Mapa de Artículos por Eje Temático y Semana del Sílabo SIS320

| Archivo | Registros bibliográficos | Eje del Sílabo SIS320 | Aplicación prevista o evidencia informada en `Quipu` |
|---|---|---|---|
| [01_human_wayfinding_wikispeedia.md](01_human_wayfinding_wikispeedia.md) | West & Leskovec (2012, WWW) | Datos históricos de interacción y grafos de conocimiento | Modelo de navegación predictiva en Wikispeedia (`51,318` rutas) + Clickstream 2026 |
| [02_clustering_particionado_y_jerarquico.md](02_clustering_particionado_y_jerarquico.md) | Sculley (2010, WWW) · Toman et al. (2020, arXiv) · Gerakidis et al. (2021, arXiv) | **U1 Sem. 2–3** (Algoritmos Genéticos) + **U2 Sem. 10–11** (K-Means, SGD, Jerárquico) | Auto-`K` con Silhouette/Davies-Bouldin + dendrograma Ward para subtemas de estudio |
| [03_reduccion_dimensiones_nmf_y_svd.md](03_reduccion_dimensiones_nmf_y_svd.md) | Lee & Seung (1999, Nature) · Gillis (2014, arXiv) | **U2 Sem. 12** (PCA y NMF) | Tópicos con `NMF` y reducción sobre TF-IDF no centrada con `TruncatedSVD` |
| [04_deteccion_anomalias_isolation_forest_y_bots.md](04_deteccion_anomalias_isolation_forest_y_bots.md) | Liu, Ting & Zhou (2008, ICDM) · Hariri et al. (2018, arXiv/TKDE) · Kadel et al. (2024, arXiv) | **U2 Sem. 13** (Detección de anomalías: univariante, Isolation Forest, KNN) | Cuarentena sin IP en producción como diseño; `ROC-AUC = 0.9984` y `4/200` FP (`2.0%`) informados en la evaluación histórica |
| [05_aprendizaje_refuerzo_y_precarga_predictiva.md](05_aprendizaje_refuerzo_y_precarga_predictiva.md) | Watkins & Dayan (1992, ML) · Alkassab et al. (2023, arXiv) · Bera et al. (2026, arXiv/HPCA) | **U2 Sem. 14–17** (RL, recompensas, MDP y Q-Learning) | Empaquetador offline Q-Learning bajo presupuesto estricto en bytes (`+3.4%` a `+15.9%` sobre Greedy) |
| [06_recuperacion_cientifica_beir_scifact_scidocs_messirve.md](06_recuperacion_cientifica_beir_scifact_scidocs_messirve.md) | Thakur et al. (2021, arXiv/NeurIPS) · Wadden et al. (2020, arXiv) · Cohan et al. (2020, arXiv) · Valentini et al. (2024, arXiv; 2025, EMNLP) | Recuperación de información, NLP y evaluación objetiva (`NDCG@5`, `MRR@5`) | Resultados informados del híbrido `0.80/0.15/0.05` en SciFact, NanoSCIDOCS EN/ES y MessIRve Perú |
| [07_mlops_deuda_tecnica_y_despliegue_continuo.md](07_mlops_deuda_tecnica_y_despliegue_continuo.md) | Sculley et al. (2015, NeurIPS) · Kreuzberger, Kühl & Hirschl (2022, preprint) · Huyen (2022, libro) | **U2 Sem. 18 / Proyecto Producción** (CI/CD/CT y mantenimiento) | Feature Store con SHA-256; diseño de cuatro workflows, Champion–Challenger y rollback |
| [08_aprendizaje_movil_offline_y_estado_del_arte.md](08_aprendizaje_movil_offline_y_estado_del_arte.md) | Trifonova & Ronchetti (2006, IJMC) · Ananthanarayanan et al. (2006, Microsoft Research) · Kim et al. (2025, arXiv) | Investigación formativa, estado del arte y gobernanza anti-gaming | Diferenciación propuesta frente a TikTok, Moodle App y OWeB |
