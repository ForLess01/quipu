# Artículo 05 — Aprendizaje por Refuerzo (`Q-Learning`, `MDP`) Aplicado a Precarga Predictiva y Caché Inteligente

## 1. Fichas bibliográficas verificadas

| Ref. | Título y Autores | Publicación / arXiv / DOI verificado | Licencia / Acceso |
|---|---|---|---|
| **A** | *Q-learning* — Christopher J. C. H. Watkins y Peter Dayan | *Machine Learning*, Vol. 8(3–4), pp. 279–292, 1992 · DOI: `https://doi.org/10.1007/BF00992698` | Springer (artículo fundacional de Q-Learning) |
| **B** | *DeePref: Deep Reinforcement Learning For Video Prefetching In Content Delivery Networks* — Nawras Alkassab, Chin-Tser Huang, Tania Lorido Botran | arXiv: `https://arxiv.org/abs/2310.07881v1` (`cs.NI`, 2023) | Preprint arXiv (verificar licencia en registro oficial) |
| **C** | *Athena: Synergizing Data Prefetching and Off-Chip Prediction via Online Reinforcement Learning* — Rahul Bera, Zhenrong Lang, Caroline Hengartner, Konstantinos Kanellopoulos, Rakesh Kumar, Mohammad Sadrosadati, Onur Mutlu | *32nd IEEE HPCA 2026* · arXiv: `https://arxiv.org/abs/2601.17615v1` (`cs.AR`, 2026) | Preprint arXiv + código abierto CMU-SAFARI |

**Relación directa con el Sílabo SIS320:** **Unidad 2 — Semanas 14, 15, 16 y 17** (*Fundamentos del Aprendizaje por Refuerzo, modelos de recompensas, modelo Markoviano MDP y Q-Learning*).

---

## 2. Fundamentos matemáticos y hallazgos verificados

### 2.1 Q-Learning y Procesos de Decisión de Markov (Watkins & Dayan, 1992)
En un **Proceso de Decisión de Markov (MDP)** definido por $(S, A, P, R, \gamma)$, un agente aprende la función valor-acción óptima $Q^*(s, a)$ sin requerir un modelo explícito de las probabilidades de transición $P$, mediante la regla temporal-difference *off-policy*:

$$Q(s_t, a_t) \leftarrow Q(s_t, a_t) + \alpha \Big[ r_{t+1} + \gamma \max_{a'} Q(s_{t+1}, a') - Q(s_t, a_t) \Big]$$

Watkins y Dayan prueban la convergencia de $Q$ a $Q^*$ con probabilidad 1 bajo las hipótesis de Q-Learning tabular, entre ellas el muestreo reiterado de cada par estado–acción y una secuencia adecuada de tasas de aprendizaje. El teorema no garantiza un tiempo de convergencia ni la optimalidad de una política entrenada con un número finito de episodios.

### 2.2 Antecedentes de RL en precarga (`DeePref`, 2023; `Athena`, 2026)
- **`DeePref`:** Estudia la precarga de video en CDN y compara un agente de aprendizaje por refuerzo con políticas basadas en popularidad. Sus resultados corresponden a ese dominio, no al empaquetado académico.
- **`Athena` (HPCA 2026):** Usa RL para coordinar predictores de accesos fuera del chip y precarga en varios niveles de caché. Informa mejoras bajo sus cargas de memoria; ilustra cómo combinar métricas en una recompensa, no cómo se comportará el paquete de Quipu.

---

## 3. Aplicación directa en `Quipu`

| Componente | Formulación especificada para `Quipu` |
|---|---|
| **Estado $s \in S$** | Tupla `(máscara_de_subtemas_cubiertos, tramo_de_presupuesto_restante)` sobre $K \in \{3,4,5\}$ grupos K-Means y cuatro tramos de presupuesto (`32` a `128` estados). Es una representación compacta: dos paquetes distintos pueden compartir estado y tener diferentes documentos o fuentes disponibles. |
| **Acciones $a \in A$** | Elegir un grupo con un documento todavía no seleccionado que quepa en el presupuesto restante, o terminar con `STOP`. El presupuesto real en bytes restringe las acciones aunque el estado lo agrupe en tramos. |
| **Recompensa $R(s,a)$** | Combina **relevancia híbrida**, **bono por nuevo subtema**, **diversidad de fuentes** y **penalización por redundancia**, con la restricción de bytes aplicada por separado. |
| **Evidencia informada frente a Greedy Top-N** | El [scorecard](../16_METRICAS_EVALUACION_Y_VERSIONES_STACK.md) informa cobertura completa en los cinco dominios de demostración y **`+3.4%` a `+15.9%`** de utilidad cuando hay redundancia temática. Es un resultado acotado a esos casos, no una garantía de cobertura, optimalidad o latencia. |

---

## 4. Otros proyectos derivables con los conocimientos de SIS320

1. **Gestión inteligente de energía solar y baterías en viviendas rurales (Puno):** Formular un MDP donde el agente Q-Learning decide cuándo cargar/descargar baterías o activar cargas agrícolas según radiación solar pronosticada, nivel de carga y tarifa/demanda.
2. **Planificador adaptativo de rutas de estudio personalizadas:** Agente RL que elige el siguiente ejercicio o tema en un tutor virtual maximizando retención a largo plazo con restricción de tiempo disponible del estudiante.
3. **Control adaptativo de semáforos o despacho de ambulancias:** Modelar intersecciones o demanda de emergencias como estados Markovianos y entrenar Q-Learning tabular para minimizar tiempos de espera acumulados.

---

## 5. Defensa ante el jurado

- **Pregunta probable:** *¿Por qué no usar un algoritmo Greedy simple ("descargar los Top-N más relevantes") en vez de Q-Learning?*
- **Respuesta técnica:** Greedy Top-N prioriza relevancia individual; Q-Learning puede reservar espacio para subtemas que los primeros resultados no cubren. La comparación debe respetar el mismo presupuesto (`bytes_used <= budget_bytes`) y exigir cobertura al menos igual a Greedy. Los resultados informados no garantizan ventaja si el ranking de partida ya es diverso.
