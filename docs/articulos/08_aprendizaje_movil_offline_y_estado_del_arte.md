# Artículo 08 — Aprendizaje Móvil Offline, Conectividad Intermitente y Gobernanza Participativa (Estado del Arte y Diferenciación)

## 1. Fichas bibliográficas verificadas

| Ref. | Título y Autores | Publicación / arXiv / DOI verificado | Licencia / Acceso |
|---|---|---|---|
| **A** | *Hoarding content for mobile learning* — Anna Trifonova y Marco Ronchetti (University of Trento) | *International Journal of Mobile Communications (IJMC)*, Vol. 4(4), pp. 459–476, 2006 · DOI: `https://doi.org/10.1504/IJMC.2006.008952` | Inderscience (antecedente directo de *content hoarding* educativo) |
| **B** | *OWeB: A Framework for Offline Web Browsing* — Ganesh Ananthanarayanan, Sean Blagsvedt, Kentaro Toyama (Microsoft Research India) | *Fourth Latin American Web Congress (LA-WEB 2006)*, IEEE · DOI: `https://doi.org/10.1109/LA-WEB.2006.25` | IEEE / Microsoft Research (antecedente clásico en países en desarrollo) |
| **C** | *Gaming and Cooperation in Federated Learning: What Can Happen and How to Monitor It* — Dongseok Kim, Hyoungsun Choi, Mohamed Jismy Aashik Rasool, Gisung Oh | *Transactions on Machine Learning Research (TMLR), 2026* · arXiv: `https://arxiv.org/abs/2509.02391v3` (`cs.LG`) | Preprint arXiv / TMLR 2026 |

**Relación directa con el Sílabo SIS320:** Sección 6.3 (*Investigación formativa: procesamiento e interpretación de información científica*), responsabilidad social universitaria en el Altiplano (UNA Puno) y diferenciación tecnológica honesta del producto.

---

## 2. Qué aporta cada antecedente y sus limitaciones

### 2.1 *Hoarding Content for Mobile Learning* (Trifonova & Ronchetti, 2006)
- Acuñó formalmente el concepto de **acopio predictivo (*hoarding*) para aprendizaje móvil**: predecir qué materiales educativos necesitará el estudiante antes de quedar desconectado y almacenarlos localmente bajo restricciones de memoria del dispositivo.
- **Limitación frente a 2026:** Se diseñó para entornos cerrados de cursos pre-etiquetados y reglas estáticas; no incorporaba búsqueda abierta multi-fuente en lenguaje natural, aprendizaje por refuerzo bajo presupuesto de bytes ni pipelines MLOps de mejora controlada.

### 2.2 *OWeB* — Microsoft Research (Ananthanarayanan, Blagsvedt & Toyama, 2006)
- Propuso un marco de navegación web offline para regiones con conectividad lenta o intermitente en países en desarrollo, combinando descargas diferidas, sincronización oportunista y caché local.
- **Limitación frente a Quipu:** `OWeB` actuaba como un proxy genérico de páginas HTML sin comprensión semántica (sin NMF, sin clustering temático, sin diversificación Q-Learning ni validación de integridad SHA-256 en PWA moderna).

### 2.3 Gobernanza contra manipulación de métricas en aprendizaje participativo (Kim et al., TMLR 2026)
- En sistemas donde múltiples usuarios contribuyen señales para mejorar un modelo compartido, los participantes (o fallos/bots) pueden distorsionar las métricas (*metric gaming*) bajo observabilidad parcial.
- Kim et al. formulan principios de gobernanza verificables: separación entre cooperación benigna y manipulación, indicadores de alerta temprana y **reglas automáticas de conmutación/protección (*auto-switch*)** cuando un umbral crítico se viola.

---

## 3. Matriz honesta de diferenciación de `Quipu` frente al estado del arte

| Capacidad | TikTok Offline | Moodle App | OWeB / Hoarding (2006) | **`Quipu` (UNA Puno, 2026)** |
|---|---|---|---|---|
| **Tipo de contenido** | Video corto secuencial | Cursos cerrados del aula | Páginas web genéricas | **Conocimiento académico bilingüe multi-fuente** (`arXiv`, `LA Referencia`/UNA Puno, `ALICIA`, `Wikipedia`, `DOAJ`, `CrossRef`, PDF propio) |
| **Consulta abierta en lenguaje natural** | No (feed pasivo) | No (árbol fijo del curso) | URLs / enlaces directos | **Sí** (`Quipu Hybrid`: `0.80 BM25 + 0.15 TF-IDF + 0.05 SVD` validado en 4 benchmarks) |
| **Organización no supervisada automática** | No visible | Manual por docente | No | **Sí** (`NMF` tópicos + `K-Means` auto-K + `Ward` jerárquico) |
| **Optimización bajo presupuesto estricto de bytes** | Lotes fijos (50–200 videos) | Descarga manual todo/nada | Heurística de enlaces | **Sí** (agente **Q-Learning MDP** maximizando relevancia + cobertura temática + diversidad de fuente) |
| **Gobernanza MLOps, privacidad y anti-envenenamiento** | Caja negra propietaria | No entrena modelo ML | Sin MLOps | **Sí** (telemetría opt-in sin PII, `Isolation Forest` Quarantine Gate, Champion–Challenger estadístico, Rollback y CI/CD/CT abiertos) |

---

## 4. Otros proyectos derivables con los conocimientos de SIS320 (enfoque social UNA Puno)

1. **Biblioteca médica/agronómica offline para postas y comunidades rurales del Altiplano:** Reutilizar la arquitectura PWA + IndexedDB + búsqueda híbrida local + Q-Learning de empaquetado para sincronizar protocolos clínicos o guías contra heladas cuando el promotor visita la capital provincial.
2. **Plataforma colaborativa de datos climáticos ciudadanos con gobernanza anti-ruido:** Aplicar los principios de Kim et al. (2026) + `Isolation Forest` para validar reportes de lluvia/heladas enviados desde zonas rurales sin permitir que sensores defectuosos corrompan el pronóstico comunitario.
3. **Asistente offline de preparación preuniversitaria (CEPREUNA):** Empaquetar bancos de preguntas, lecturas y retroalimentación adaptativa en menos de 15 MB para estudiantes de provincias con conectividad móvil intermitente.

---

## 5. Defensa ante el jurado

- **Pregunta probable:** *¿Pero esto ya no existe en TikTok, Moodle App o navegadores offline?*
- **Respuesta técnica:** Reconocemos explícitamente esos antecedentes en nuestro estado del arte (**Trifonova & Ronchetti 2006**, **OWeB de Microsoft Research 2006**, Moodle App y TikTok). La diferencia sustancial de **Quipu** no es "guardar archivos offline", sino **unificar en un solo producto auditable**: (1) búsqueda académica libre bilingüe incluyendo tesis de la **UNA Puno**, (2) organización no supervisada + empaquetado óptimo por **Q-Learning** bajo presupuesto real de megabytes, y (3) un **ciclo MLOps completo** con cuarentena `Isolation Forest` y promoción estadística Champion–Challenger que impide que datos defectuosos degraden la IA.
