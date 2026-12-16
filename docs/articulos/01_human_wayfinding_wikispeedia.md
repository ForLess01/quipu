# Artículo 01 — Navegación Humana en Redes de Información (`Wikispeedia`)

## 1. Ficha bibliográfica verificada

| Campo | Detalle verificado |
|---|---|
| **Título** | *Human Wayfinding in Information Networks* |
| **Autores** | Robert West y Jure Leskovec (Stanford University) |
| **Publicación** | *Proceedings of the 21st International Conference on World Wide Web (WWW '12)*, pp. 619–628, 2012 |
| **DOI / URLs verificadas** | `https://doi.org/10.1145/2187836.2187920` · `https://dl.acm.org/doi/10.1145/2187836.2187920` · PDF Stanford InfoLab: `http://i.stanford.edu/~west1/pubs/West-Leskovec__Human-Wayfinding-in-Information-Networks__WWW2012.pdf` |
| **Dataset asociado** | Stanford SNAP **Wikispeedia** (`51,318` rutas terminadas, `119,882` aristas, `4,604` artículos) — verificado en `data/raw/wikispeedia/` |
| **Relación con SIS320** | Logro general del curso (*resolver problemas mediante datos históricos*) + Unidad 2 (modelado probabilístico de transiciones en grafos y procesos secuenciales Markovianos) |

---

## 2. Problema y tesis central

En redes de información hipertextual (como Wikipedia o repositorios académicos), un usuario que busca llegar desde un concepto origen $s$ hasta un objetivo $t$ **no conoce la topología global del grafo**, solo observa los enlaces salientes del nodo actual. West y Leskovec analizan decenas de miles de recorridos humanos reales del juego *Wikispeedia* para descubrir qué heurísticas cognitivas emplean las personas y si un modelo estadístico puede predecir el siguiente clic.

### Hallazgos clave del artículo
1. **Estrategia humana bifásica (*zoom-out / zoom-in*):** En los primeros pasos, las personas priorizan nodos de **alto grado** (*hubs* estructurales como *United States*, *Europe*, *Peru*, *Science*) para acercarse al vecindario del tema; en los pasos finales, priorizan la **similitud semántica** con el objetivo $t$.
2. **Recorridos frente a camino mínimo:** Las rutas humanas tienden a ser más largas que el camino mínimo. En el [perfil local de Wikispeedia](../datasets/01_wikispeedia.md), **17.53%** de las rutas contiene retrocesos (`<`); es un dato del perfil, no una métrica del recomendador de Quipu.
3. **Predecibilidad del siguiente salto:** Combinando el grado estructural del enlace candidato con su proximidad semántica/coocurrencia respecto a la meta, los agentes estadísticos alcanzan tasas de acierto muy superiores al azar o a reglas fijas basadas únicamente en popularidad.

---

## 3. Aplicación directa en `Quipu`

| Aporte del artículo | Diseño previsto y evidencia informada en `Quipu` |
|---|---|
| **Dinámica de dos fases (hub → tema)** | Para **Ruta Guiada** (ej. `Peru → Lake Titicaca`), Wikispeedia permite estimar transiciones condicionadas a la meta; [Clickstream ES](../datasets/02_wikimedia_clickstream.md) aporta frecuencias agregadas sin meta (`60,209` aristas retenidas, incluidas las `12,209` aristas Perú/Altiplano/académicas detectadas por el filtro). |
| **Evaluación temporal** | El [scorecard](../16_METRICAS_EVALUACION_Y_VERSIONES_STACK.md) informa `35,406` rutas para entrenamiento, `7,535` para validación y `7,549` para prueba (`50,490` tras limpieza). El candidato limpio pasa de `64.300%` a `65.148%` en Top-5 (`+0.848 pp`: `WAIT`, por debajo de `+1.0 pp`); con lote duplicado 20× cae a `63.783%` (`REJECT`). |
| **Límite de cobertura histórica** | Wikispeedia termina en 2014 y proviene de Wikipedia for Schools (inglés). Para contenido reciente, la especificación prevé cosecha por `topic_id` de cinco temas curados en el servidor; la consulta libre se ejecuta solo en el dispositivo. |

---

## 4. Otros proyectos derivables con los conocimientos de SIS320

1. **Asistente de rutas de estudio para repositorios universitarios (UNA Puno):** Construir un grafo de prerrequisitos entre sílabos y tesis de ingeniería, aplicando modelado de transiciones + clustering para sugerir qué lecturas previas descargar antes de un examen.
2. **Predicción de abandono en aulas virtuales (Moodle):** Usar secuencias de clics de estudiantes (grafos de navegación + modelos de clasificación supervisada de Unidad 1 como Random Forest/SVM) para detectar patrones de retroceso excesivo y alerta temprana de deserción.
3. **Ruteo semántico de documentación técnica empresarial:** Indexar wikis internas (Confluence/Notion) para anticipar el siguiente documento técnico que un ingeniero de soporte consultará al resolver un incidente.

---

## 5. Defensa ante el jurado

- **Pregunta probable:** *¿Por qué usar un dataset de 2008–2014 como Wikispeedia si el proyecto es de 2026?*
- **Respuesta técnica:** Wikispeedia ofrece **`51,318` rutas humanas multisalto terminadas** con origen, meta y marca temporal, útiles para evaluar navegación sin mezclar el pasado con el futuro. Clickstream complementa esa evidencia con frecuencias recientes, no con trayectorias; MessIRve Perú aporta consultas de recuperación en español, no sesiones de navegación.
