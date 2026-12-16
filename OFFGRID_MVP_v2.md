# OFFGRID · Qué descargar antes de perder la conexión

**MVP de la segunda unidad · SIS320 · UNA Puno · 15 de diciembre de 2026**  
Especificación funcional y técnica v2 · Complemento del ensayo de Wikispeedia

> **La promesa al estudiante.** Antes de salir, elige una lectura y una meta. OFFGRID guarda lo indispensable y propone hasta cinco páginas adicionales. Durante el viaje muestra qué puede abrir, conserva los apuntes y recuerda qué faltó. El estudiante puede utilizar todo el producto sin compartir su actividad.

**Decisión de diseño.** Una consulta puede modificar el paquete que se prepara ahora. Solo las interacciones autorizadas, validadas y evaluadas en conjunto pueden influir en una futura versión general. La última versión entrenada es candidata. El teléfono mantiene la última versión aprobada y verificada que pueda ejecutar.

**Estado de avance.** Se han ejecutado experimentos históricos y pruebas locales de las reglas de decisión del anexo. Las pantallas, la sincronización real, el despliegue, las pruebas entre dispositivos y los resultados con alumnos corresponden a la implementación pendiente. Esta revisión acota el MVP previo y conserva su experimento de referencia.

## 1. Qué tendrá la primera entrega

| Decisión | Alcance exacto |
|---|---|
| Producto | PWA instalable por URL HTTPS, pensada para teléfono y utilizable en computadora |
| Usuario principal | Estudiante sin cuenta. Almacenamiento local de sus paquetes, apuntes y solicitudes |
| Objetivo del modelo | Incluir el siguiente artículo opcional que el lector realmente intente consultar entre un máximo de cinco sugerencias |
| Catálogo inicial | Una colección piloto de 15 fichas propias en español sobre Perú y su entorno, con enlaces revisados, procedencia y tamaño real. El catálogo se versiona |
| Interacción de referencia | Partir de Perú. Elegir entre Lago Titicaca y Machu Picchu. Fijar el inicio y la meta como esenciales. Permitir añadir una lectura manual |
| Presupuesto | De 1 a 5 sugerencias. Cinco por defecto. Mostrar peso medido de los archivos y el límite en bytes por paquete. Si cabe toda la colección, ofrecer guardarla completa |
| Administración | Una vista protegida de resultados y versiones para TI. Solo el flujo de publicación puede modificar la versión activa |
| Prueba académica | Una ruta con señal, una apertura en frío sin red, un artículo ausente, una sincronización, un lote defectuoso rechazado y un modelo anterior conservado |

**Colección editorial de prueba.** Perú, Lago Titicaca, Machu Picchu, América del Sur, Bolivia, Imperio inca, Andes, Lima, Chile, Brasil, Argentina, Ecuador, océano Pacífico, agricultura y biodiversidad. Mantener mapas explícitos de identificadores, por ejemplo `Peru`, `Lake_Titicaca` e `Inca_Empire`. El catálogo publicado debe incluir título, cuerpo, revisión, fuente, atribución, enlaces, bytes y huella verificable. Solo se recomiendan fichas que existan y tengan enlaces desde la lectura inicial.

El catálogo pequeño sirve para comprobar el producto. Si las 15 fichas caben y el objetivo es leerlas todas, la descarga completa es la opción adecuada. El valor experimental de elegir se mide con un límite idéntico para todas las estrategias. Los porcentajes de Wikispeedia no son métricas de estas 15 fichas.

**Fuera del MVP.** Navegación por cualquier dominio, predicción del trayecto geográfico, GPS, perfiles entre dispositivos, edición de cursos desde la web, videos, chat, recomendaciones generativas y aprendizaje por refuerzo en producción. Se pospone el modo de dos saltos para no confundir acierto del próximo enlace con continuidad completa.

## 2. Usuarios y permisos

| Perfil | Acciones | Límites |
|---|---|---|
| Estudiante | Leer, buscar, elegir inicio y meta, guardar o sustituir sugerencias, escribir notas, encolar artículos, revisar o borrar datos locales, decidir si comparte uso | Sin acceso a datos de terceros, entrenamiento o despliegue |
| Editor docente | Preparar fichas y enlaces, proponer recorridos y corregir material mediante una revisión del catálogo en el repositorio | No necesita un panel propio ni acceso al historial de alumnos |
| Responsable de TI | Revisar lotes agregados, métricas, causas de exclusión, versiones y evidencia. Solicitar un piloto o reversión con motivo registrado | Sin acceso al texto de búsquedas ni a apuntes. La interfaz no puede saltarse controles automáticos |

Hay dos experiencias de interfaz, estudiante y TI. El editor participa mediante el repositorio. La docente evaluadora puede probar la vista de estudiante desde su propio teléfono y observar el panel de TI compartido por el equipo.

## 3. Pantallas y flujo de uso

En móvil habrá cuatro accesos inferiores, **Biblioteca**, **Guardados**, **Pendientes** y **Ajustes**. El planificador y el lector se abren desde la colección. En escritorio se mantiene la misma estructura con un índice lateral. Los estados siempre tienen palabras además de iconos. Los botones son operables con teclado y el foco vuelve al enlace de origen cuando se cierra un aviso.

| Pantalla | Qué ve y qué hace el usuario | Cuándo está completa |
|---|---|---|
| 1 · Biblioteca | Buscador en el teléfono, colección, última lectura y botón «Preparar viaje». Distingue catálogo disponible de artículo descargado | Filtrar «Titicaca» no descarga nada ni envía el texto al servidor. La primera visita sin paquete explica que necesita conexión |
| 2 · Preparar viaje | Selección de inicio y objetivo, tope, dos esenciales, sugerencias ordenadas, motivo, tamaño, fijar, retirar y «Guardar paquete» | Cambiar la meta recalcula la lista. Un artículo fijado pasa a esenciales y deja de contar como predicción. Si los esenciales no caben, no se inicia una descarga incompleta |
| 3 · Guardados y descarga | Progreso por archivos y bytes verificables, estado «Preparando», «Parcial» o «Listo», versión y «Verificar» | «Listo» exige todos los archivos elegidos, interfaz incluida. Si se corta una actualización, el paquete anterior permanece disponible |
| 4 · Lector | Artículo, enlaces rotulados «Guardado» o «Requiere conexión», nota local y controles de tamaño. Un enlace ausente ofrece «Dejar pendiente» | Un clic voluntario se registra antes de conocer el resultado, con permiso. Un fallo permite continuar la lectura y conserva la posición |
| 5 · Pendientes | Elementos únicos, motivo, tamaño y «Descargar ahora» al volver la señal. El usuario puede cancelar | Sincronizar métricas y descargar contenido son dos acciones distintas. Una descarga reintentada no genera un nuevo clic de lectura |
| 6 · Ajustes | Uso de almacenamiento, opción desactivada por defecto para compartir uso, historial temporal, borrar cola, exportar notas y versión local | Rechazar o revocar detiene la captura y purga envíos locales pendientes. El lector sigue funcionando |
| 7 · Operación TI | Pestañas «Lotes», «Comparar», «Versiones» y «Pruebas». Muestra versiones, volumen elegible, motivos de descarte, métricas y decisión | La vista explica por qué una versión se acepta, espera o se rechaza. Un perfil sin autorización no puede publicar ni revertir |

### Ejemplo que se puede explicar sin terminología técnica

Rendo abre Perú y elige Lago Titicaca. En el ensayo histórico, el modelo ordenó América del Sur, Bolivia, Imperio inca, Andes y Lima. Al cambiar a Machu Picchu, el modelo completo incluyó Japón entre las primeras opciones. La colección piloto lo excluye por carecer de ficha. El motor debe filtrar y volver a ordenar los candidatos existentes, sin inventar enlaces ni programar a mano una lista por destino.

Con la primera meta, Rendo guarda Perú y Lago Titicaca más las cinco sugerencias. Durante el viaje abre Bolivia por primera vez. Después intenta abrir Chile, que no se guardó. OFFGRID marca Chile como pendiente. Al volver la señal puede descargarlo. Para la métrica del primer clic, Bolivia fue un acierto. Chile cuenta como una necesidad posterior insatisfecha. En otra sesión en la que Chile fuera el primer intento opcional, sí sería un fallo de las cinco sugerencias.

## 4. Qué aprende el sistema de cada interacción

**Personalización inmediata.** La meta activa, las páginas ya guardadas y las decisiones explícitas de fijar o retirar modifican el paquete local. Retirar una página significa «no incluir en este viaje». No equivale a que el tema desagrade al usuario. En la primera versión no se entrena un perfil individual persistente ni se necesita enviar información para recibir sugerencias.

**Mejora colectiva.** Con autorización separada, el sistema recopila eventos mínimos. El proceso de entrenamiento trabaja por lotes. El usuario puede ver el resultado de una decisión aunque nunca se conecte al servicio de métricas. Una nota, una consulta escrita o una descarga en segundo plano no equivalen a una solicitud de lectura.

| Señal | Ejemplo | Cómo se utiliza |
|---|---|---|
| Búsqueda escrita | «Cómo llegar al Titicaca» | Filtrar localmente. No enviar el texto, ni las teclas, ni términos incompletos |
| Inicio y meta confirmados | Perú → Titicaca | Contexto conocido antes de recomendar. Usar identificadores del catálogo |
| Recomendación mostrada | Lista ordenada de cinco fichas | Conservar la lista original para saber qué pudo elegir. Mostrar un enlace no demuestra que le interesó |
| Paquete confirmado | Dos obligatorias, cinco adicionales, versión y bytes | Congelar elección final, sustituciones y contenido existente antes de descargar |
| Descarga automática | Lima precargada | Control de integridad y costo. Excluir como señal de interés |
| Intento voluntario | Clic sobre Bolivia o Chile | Señal primaria, incluso si el artículo falta. Vincular al contexto anterior al clic |
| Resultado de apertura | Local, red, ausente, error de integridad | Separar calidad de recomendación de fallos de almacenamiento o transporte |
| Marcar como pendiente | Chile sin señal | Evidencia complementaria de necesidad. No duplicar la petición inicial |
| Retirar o fijar | Cambiar Lima por Chile | Respetar en el paquete y medir ajustes. Excluir la elección manual del mérito del modelo |
| Nota, tiempo abierto, recarga | Texto privado, pestaña olvidada o botón atrás | Conservar notas solo en el equipo. Ninguno se toma como evidencia suficiente para entrenar |

### Cómo se evita un círculo de recomendaciones

Si solo se cuentan artículos descargados, el sistema seguirá recomendando lo que él mismo decidió guardar. Para reducir ese sesgo se mantienen visibles los enlaces ausentes y se registran los intentos fallidos. El orden editorial del artículo permanece estable. Se distingue un clic en la lista sugerida de otro sobre un enlace del texto. Para la evaluación principal se usan intentos desde el texto. Las visitas provocadas por la lista se informan aparte.

No abrir nada tampoco demuestra rechazo. Las sesiones sin un primer intento válido se reportan como «sin decisión observable». Nunca se añaden al denominador de aciertos como si fueran errores. También se informa cuántas quedaron fuera para no ocultar poca participación.

## 5. Contrato entre el cliente y el servicio de datos

| Registro | Campos mínimos | Regla de integridad |
|---|---|---|
| Decisión | `decision_id`, sesión aleatoria de corta duración, secuencia, versión del cliente, modelo, catálogo, inicio, meta, candidatos, posición, esenciales y presupuesto | Inmutable al confirmar. Si se cambia la meta se genera otra decisión |
| Paquete | `pack_id`, `decision_id`, archivos verificados, elecciones manuales, bytes, estado y revisión | Conservar la diferencia entre lo recomendado y lo finalmente disponible |
| Evento | `event_id`, `decision_id`, secuencia local, tipo, artículo, origen de interacción, estado de red, resultado si aplica y versión de consentimiento | Identificador único por suceso. Ordenar por secuencia local, incluso si la subida llega tarde |
| Lote | `batch_id`, recepción, intervalo observado, conteos aceptados, excluidos, tardíos y huella del conjunto | Conservar procedencia. Un lote reenviado no se agrega dos veces |
| Versión | `release_id`, versión base, modelo, esquema compatible, catálogo, huella, código, datos, métricas, decisión y motivo | Una publicación identifica el conjunto completo y la referencia de recuperación |

**Privacidad propuesta.** Permiso opcional y reversible. Sin cuenta estudiantil, GPS, IP en el conjunto de entrenamiento, notas, texto libre ni nombre. Configurar los registros del servicio para no conservar cuerpos de peticiones ni identificadores innecesarios. Los eventos son seudónimos y la actividad puede ser sensible. Propuesta de retención de 7 días para eventos locales no enviados y 30 días para eventos aceptados en el servidor. Tras ese plazo, conservar solo estadísticas agregadas y trazabilidad de versiones. Documentar cómo se eliminan los registros aún vinculables mediante un comprobante local y qué agregados dejan de ser individualizables. Revocar no modifica por sí solo un modelo ya entrenado.

### Flujo cuando regresa la conexión

1. Si el usuario consintió, escribir cada evento en una cola local con identificador estable. Mantener separadas la cola de artículos y la de métricas.
2. Al abrir la app con red, reintentar con espera creciente. El servidor responde por identificador con «aceptado», «ya recibido», «rechazo permanente» o «reintentar». El cliente elimina confirmados, registra los rechazos y conserva transitorios.
3. Unir decisión, paquete e intento. Poner en cuarentena eventos con secuencia imposible, catálogo desconocido, enlaces ajenos, versión incompatible o decisión ausente. Intentar enlazar eventos tardíos antes del cierre del lote.
4. Eliminar reenvíos por identificador. Limitar a un primer intento elegible por decisión y resumir repeticiones dentro de una sesión. No deduplicar globalmente dos consultas iguales de personas distintas.
5. Filtrar datos de desarrollo, ensayos del equipo y pruebas automáticas mediante entornos separados. Inspeccionar actividad masiva o distribución anómala antes de mezclarla. Un tema poco frecuente no se descarta por ser minoritario.
6. Cerrar una instantánea con huella. Los datos tardíos se consideran en el siguiente ciclo. Si faltan decisiones o hay un cambio de catálogo sin equivalencias válidas, conservar la versión actual.

**Ejemplo de conteo.** El laboratorio del anexo procesa siete entradas controladas. Conserva una petición voluntaria de Chile que no estaba descargado. Aparta un reenvío, una precarga automática, un evento de demostración, un salto posterior para la métrica primaria, una entrada sin permiso y otra con catálogo inconsistente. Los seis motivos se registran por separado. En producción, los eventos sin permiso no deberían salir del equipo.

## 6. Cómo se forma un candidato

**Versión inicial.** Mantener el comparador de Wikispeedia con sus parámetros congelados. El modelo calcula señales a partir de transiciones, frecuencia por origen y meta, enlaces que acercan al destino, artículos que suelen aparecer en recorridos hacia la misma meta y grupos temáticos de K-Means. La asociación de páginas con recorridos aporta más que el agrupamiento en la prueba anterior. La aplicación debe mostrar el motivo dominante como orientación, nunca una probabilidad de éxito sin calibrar.

**En uso real.** El servicio genera una tabla separada de solicitudes locales autorizadas por origen, meta y artículo. Se cuentan también los intentos fallidos. Para un contexto con datos escasos se conserva el orden inicial. Para probar adaptación, normalizar los puntajes iniciales dentro de los enlaces elegibles y combinarlos con la frecuencia relativa de primeros intentos en ese contexto. Probar pesos locales de 0, 0,10 y 0,25 en validación temporal. El peso cero es el control. No mezclar clics sueltos con rutas completas como si tuvieran el mismo significado. Este ajuste local todavía no se ha medido en estudiantes.

El agrupamiento se mantiene congelado al actualizar los conteos. Se recalcula y compara por separado cuando cambie sustancialmente el catálogo o su taxonomía. Así se puede saber qué causó una mejora. Con quince fichas no se debe volver a ajustar un modelo de veinte grupos. Se usa la asignación del catálogo histórico donde corresponda y una ruta editorial para temas nuevos.

**Frecuencia propuesta.** Sincronizar eventos al volver la conexión y validar lotes diariamente. Revisar semanalmente si hay suficiente evidencia para construir un candidato, o activar manualmente una reproducción histórica para la clase. La falta de datos produce «Esperando evidencia». Nunca obliga a reentrenar ni a publicar.

## 7. Prueba ejecutada · ¿Ayuda incorporar más actividad?

Se reutilizaron los [datos de Wikispeedia](https://snap.stanford.edu/data/wikispeedia.html) del estudio original. El corte inicial contiene 35 406 rutas. Se actualizaron los conteos con prefijos cronológicos del lote posterior de 7 535, manteniendo fijos los 20 grupos y los pesos. Cada fila se compara sobre los mismos 7 549 recorridos siguientes, con objetivo conocido y cinco posiciones disponibles. Los prefijos se solapan, por lo que no se deben sumar entre filas.

| Actualización frente a la base | Rutas contabilizadas | Aciertos en 7 549 | Acierto con cinco | Gana / pierde frente a la base |
|---|---:|---:|---:|---:|
| Base | 35 406 | 4 854 | 64,30 % | 0 / 0 |
| +100 | 35 506 | 4 853 | 64,29 % | 3 / 4 |
| +500 | 35 906 | 4 854 | 64,30 % | 13 / 13 |
| +1 000 | 36 406 | 4 868 | 64,49 % | 29 / 15 |
| +2 500 | 37 906 | 4 867 | 64,47 % | 62 / 49 |
| +5 000 | 40 406 | 4 894 | 64,83 % | 118 / 78 |
| +7 535 | 42 941 | 4 921 | 65,19 % | 166 / 99 |
| Lote repetido 20 veces, prueba artificial | 186 106 | 4 815 | 63,78 % | 278 / 317 |

**Lectura del resultado.** Con 500 rutas más, el total empata, pero 13 casos ganan y 13 pierden. Con el lote completo hay 166 aciertos recuperados y 99 perdidos, una diferencia neta de 67 y una mejora de 0,89 puntos porcentuales. No todos los lectores ganan cuando mejora el promedio.

El ensayo de duplicados introduce veinte copias del mismo lote para representar un fallo de sincronización sin controles. Las 186 106 filas contabilizadas no son observaciones únicas. La cobertura desciende al 63,78 %. En el producto se debe bloquear la duplicación en la ingesta y evitar que una base contaminada llegue al entrenamiento.

**Un efecto visible.** Para Perú → Lago Titicaca, antes y después del lote limpio permanecen América del Sur, Bolivia, Imperio inca, Andes y Lima. Con el lote repetido, en el catálogo histórico completo entran Argentina e «Instrumento musical» y salen Andes y Lima. Esta consulta ilustra el riesgo de sobreponderar rutas. No establece por sí sola que una recomendación sea incorrecta.

**Límite.** El conjunto de 7 549 se ha consultado en análisis anteriores. Es una comparación retrospectiva, no una certificación independiente de una actualización. Se midieron cupos de artículos, sin tamaños reales, cambios de comportamiento provocados por la interfaz ni comprobación en usuarios de la UNA. Las cifras sirven para fundamentar controles. No autorizan publicar el candidato.

## 8. Qué significa mantener la mejor versión

La meta es conservar la mejor versión **aprobada para la población y el contexto evaluados**. Ningún sistema puede saber de antemano cuál acertará en cada consulta. Para un teléfono desconectado, la referencia es su última versión local válida. La fecha de entrenamiento no decide qué versión usar.

### Métricas operativas

| Indicador | Cálculo y propósito |
|---|---|
| Acierto con cinco | Decisiones cuyo primer intento opcional desde el texto aparece en las cinco sugerencias originales ÷ decisiones elegibles. Inicio y meta nunca puntúan. Evaluar aparte paquetes de 1 a 4 cupos |
| Lectura realmente disponible | Primeras solicitudes opcionales sin red que pudieron abrirse localmente ÷ todas esas solicitudes, incluidas las ausentes |
| Integridad esencial | Archivos obligatorios abiertos y verificados ÷ obligatorios esperados. Fallar en un esencial bloquea la versión |
| Desperdicio de bytes | Bytes de extras descargados y sin abrir durante siete días ÷ bytes de extras descargados en paquetes con siete días completos. Si falta seguimiento, informar «sin datos» |
| Cobertura de evidencia | Decisiones con intento observable, sin intento, incompletas y rechazadas. Informar cantidades por inicio, meta, versión y presupuesto |
| Ganancias y pérdidas | En los mismos casos, cantidad de aciertos exclusivos de cada versión, además de la diferencia neta |

La comparación predictiva usa la lista original antes de sustituciones manuales y un catálogo congelado. Si se añade manualmente un esencial, se recalcula la decisión antes de confirmarla. Las métricas de lectura y bytes miden el paquete entregado. Evaluar por separado lo fijado, lo ya almacenado y lo elegido por el modelo. Para estimar desperdicio de un candidato que todavía no se mostró solo se puede hacer una reproducción aproximada. La comprobación real requiere un piloto.

### Decisión de publicación

Los valores siguientes son criterios iniciales de diseño, no requisitos de la docente. Fijarlos antes de mirar un lote nuevo. Aplicar la misma colección, pesos de coste, cupos y límite en bytes a la activa y la candidata. Reservar un periodo de entrenamiento, otro para elegir parámetros y uno posterior intacto para decidir. Mantener la sesión completa en un único periodo.

| Estado | Condición propuesta | Qué ve el lector |
|---|---|---|
| Bloquear | Datos contaminados sin resolver, archivos incompatibles, prueba offline fallida o paquete incompleto | Paquete y versión anterior |
| Esperar | Sin periodo nuevo, menos de 500 decisiones elegibles en evaluación, menos de 50 por segmento principal definido de antemano, medidas ausentes o comparación desigual | Versión anterior. El panel explica qué falta |
| Rechazar | Baja el acierto global, un segmento principal pierde más de 2 puntos porcentuales o el desperdicio aumenta más de 1 punto | Versión anterior y causa registrada |
| Esperar por ganancia pequeña | Menos de 1 punto porcentual sobre la **versión activa**, o el límite inferior del intervalo de confianza del 95 % de la diferencia no supera cero | Versión anterior |
| Proponer piloto | Se superan los controles previos y las pruebas de regresión | Solo los equipos de prueba autorizados reciben la candidata |
| Aprobar o revertir | TI verifica resultados del piloto. Si hay pérdida de integridad, empeoramiento confirmado o fallo de inicio, se restaura la referencia anterior | La versión aprobada se aplica a paquetes nuevos al recuperar conexión |

Para el intervalo, remuestrear sesiones completas de manera pareada, por ejemplo 2 000 repeticiones, recalcular la diferencia y tomar los percentiles 2,5 y 97,5. Si los datos son escasos, mostrar la incertidumbre. El mínimo de 500 no garantiza potencia estadística. No se calculó este intervalo con el ensayo reutilizado.

El umbral de un punto sobre la versión activa regula las actualizaciones. La referencia anterior de dos puntos frente a una regla simple corresponde a justificar el modelo inicial. Son decisiones distintas. En esta prueba el lote limpio mejora 0,89 puntos, por lo que seguiría en espera incluso si hubiera superado los demás controles.

### Cómo se actualiza sin interrumpir la lectura

1. El servicio registra una publicación inmutable con versión de cliente compatible, catálogo, modelo, huellas, fecha y referencia anterior. Un puntero identifica la publicación aprobada.
2. El cliente conectado consulta el manifiesto. Descarga a un espacio temporal y comprueba procedencia, huellas, formato, memoria suficiente y una recomendación de control.
3. Si falla algo, desecha el intento y conserva la versión actual. Si todo pasa, cambia el puntero local al iniciar un paquete nuevo. No se sustituye la colección que un estudiante está leyendo.
4. Los paquetes existentes conservan su manifiesto y notas. Una actualización de contenido se ofrece por separado. Nunca se retira el modelo anterior antes de verificar el nuevo.
5. Si se revierte la versión en el servidor, los equipos conectados vuelven a la estable en la próxima comprobación. Un equipo sin red no puede recibir una revocación remota en ese momento. Debe poder volver a la copia local anterior si detecta un fallo.
6. Sin modelo compatible, permitir solo selección manual y anunciarlo en la interfaz. Registrar la incidencia sin atribuir esas decisiones a la IA.

## 9. Qué tendrá el panel de TI

**Cabecera.** Entorno visible en todo momento, «Demostración histórica», «Piloto» o «Producción». Mostrar publicación activa, modelo candidato, versión previa recuperable y fecha de última sincronización. Si no hay usuarios reales, el panel de producción muestra «Sin actividad».

| Pestaña | Información visible | Acciones |
|---|---|---|
| Lotes | Recibidos, duplicados, rechazados por causa, tardíos, elegibles, ventana y huella | Validar o examinar incidencias agregadas |
| Comparar | Activa frente a candidata, misma población, tamaño, aciertos, pérdidas, segmentos, bytes y pruebas faltantes | Ejecutar reproducción, exportar informe y solicitar piloto si cumple |
| Versiones | Historial de estados, aprobación, motivo, compatibilidad, referencia anterior y fecha | Aprobar tras piloto o revertir con confirmación y registro |
| Pruebas | Ejecución, cambio asociado, prueba de caché, cola, integridad, publicación y resultado | Abrir evidencia y volver a ejecutar el flujo autorizado |

**Ejemplo de mensaje del panel.** «Se conserva v1. El candidato recuperó 166 consultas y perdió 99. Ganancia neta de 0,89 puntos. Falta una ventana nueva y la validación del consumo de datos». Esta explicación evita mostrar un indicador verde por haber terminado el entrenamiento.

## 10. Arquitectura mínima y automatización

| Pieza | Función |
|---|---|
| Cliente PWA | Biblioteca, planificador, cálculo de sugerencias, lector, paquetes, notas y cola local |
| Servicio de eventos | Recibir lotes con permiso, validar identificadores y devolver un resultado por evento. Una restricción de unicidad persistente evita duplicados entre reintentos |
| Base de datos | Decisiones, eventos mínimos, lotes y auditoría de publicaciones. Entornos separados para pruebas y actividad real |
| Proceso de entrenamiento | Producir instantáneas, estadísticas, candidato, métricas y reporte comparable |
| Registro de versiones | Almacenar artefactos, huellas y manifiestos inmutables. Mantener una referencia activa y otra de recuperación |
| Administración | Acceso restringido a informes y acciones auditadas. La credencial de publicación permanece en el servidor |

La lectura usa el dispositivo. El servicio de datos es necesario para aprender de varias instalaciones y gestionar publicaciones. A diferencia del lector inicial estático, esta revisión añade un servicio pequeño para las funciones compartidas. No hace falta que esté disponible en cada clic.

| Flujo | Activación | Condición comprobable |
|---|---|---|
| Integración continua | Propuesta de cambio | Ejecutar pruebas de datos, listas, modo sin red, duplicación y migración. Un fallo bloquea la integración |
| Despliegue de software | Cambio aprobado | Publicar cliente y servicio, consultar URL real y comprobar compatibilidad con el modelo activo |
| Mantenimiento de modelo | Lote autorizado o reproducción manual | Filtrar, construir candidato y comparar. Terminar el cálculo no cambia la versión activa |
| Seguimiento | Tras despliegue y en revisión programada | Detectar fallos, comprobar métricas, registrar alerta y revertir con evidencia |

### Demostración de 22 minutos

| Tiempo | Qué ocurre en pantalla | Rúbrica |
|---|---|---|
| 0–5 min | La docente elige una meta. En inglés se prepara un paquete, se apagan datos y Wi-Fi, se reabre la PWA y se consulta un enlace guardado y otro ausente | Funcionamiento, 3 puntos |
| 5–11 min | Mostrar rutas reales, separación temporal, variables, K-Means y comparación con y sin grupos. Explicar 166 ganancias y 99 pérdidas | Entrenamiento, 3 puntos |
| 11–14 min | Escanear QR de producción, identificar cliente, catálogo y modelo. Confirmar que el paquete persiste | Despliegue, 2 puntos |
| 14–18 min | Recuperar la red. Reenviar un evento con el mismo ID y mostrar una única incorporación. Ejecutar el flujo con un lote histórico en el entorno de demostración | Automatización, 2 puntos |
| 18–22 min | Bloquear una versión dañada, explicar por qué no se promociona una mejora pequeña y mostrar recuperación del modelo previo en pruebas | Pruebas, 2 puntos |

**Frase para la exposición.** “This page was requested while the phone was offline. Even though it could not open, the request still matters. When the connection returns, the app sends it once, with permission. We compare the candidate against the current model and keep the current version if the evidence is insufficient.”

Para los ocho puntos del informe, incluir herramientas, estructura del repositorio, instalación desde cero, flujos con entradas y salidas, evidencias y URL accesible del video. Una prueba del anexo no sustituye la ejecución del pipeline publicado.

### Orden de construcción y criterios de cierre

1. **Lector y publicación.** Abrir la URL desde otro teléfono, descargar el paquete, reiniciar sin red, conservar apuntes y fallar de forma explícita al abrir un artículo ausente.
2. **Modelo real.** Cambiar la meta, calcular el orden desde datos versionados y verificar que los resultados no proceden de listas escritas a mano.
3. **Señales.** Probar permiso desactivado, cola offline, sincronización repetida y petición fallida conservada. Al apagar el permiso no deben salir nuevos eventos de uso.
4. **Control de versiones.** Ensayar las tres rutas de prueba, lote inválido, mejora insuficiente y candidato apto para piloto. Verificar que un cliente sin red conserva la versión local.
5. **Documentación y grabación.** Guardar evidencia de cada flujo, URL, versión, fechas y resultados. Si falta tiempo, reducir catálogo y presentación visual del panel antes de recortar la verificación sin conexión o las pruebas de integración.

## 11. Anexo reproducible

El bloque siguiente ejecuta 15 comprobaciones locales con eventos y controles simulados. La opción histórica reproduce las ocho filas del experimento a partir de los mismos tres archivos del informe inicial. La función de decisión recibe indicadores previamente calculados. No implementa almacenamiento persistente, verificación criptográfica, estimación del intervalo ni descarga de versiones.

- Guardar el bloque como `offgrid.cjs` y ejecutar `node offgrid.cjs` para las comprobaciones sin datos externos.
- Para reproducir el ensayo histórico, guardar junto al script [paths_finished.tsv](https://raw.githubusercontent.com/plspeziali/Wikispeedia-BigData/main/dataset/paths_finished.tsv), [links.tsv](https://raw.githubusercontent.com/plspeziali/Wikispeedia-BigData/main/dataset/links.tsv) y [categories.tsv](https://raw.githubusercontent.com/plspeziali/Wikispeedia-BigData/main/dataset/categories.tsv). Ejecutar `node offgrid.cjs --historico` desde esa carpeta.
- La fila de 186 106 registros es una inyección intencional de duplicados. El script la aplica después de los controles para medir el daño hipotético. Las pruebas de eventos son ejemplos en memoria y suponen que el lote ya está ordenado por sesión.

**Bases de diseño.** Indicaciones.md, objetivos y rúbrica de la unidad. Silabo_SIS320_y_Contenido_Unidad_2.md, semanas 10 a 18. OFFGRID_SIS320.md, análisis y cortes originales. Los umbrales, catálogo, permisos y alcance son propuestas de esta revisión.

```javascript
// Laboratorio local de OFFGRID. El ejemplo no cambia ninguna versión desplegada.
const assert = (ok, s) => { if (!ok) throw new Error(s) };
function filtrar(eventos, decision) {
  const ids = new Set(), inicio = new Set(), aceptados = [], excluidos = [];
  for (const e of eventos) {
    const d = decision.get(e.decisionId);
    let razon = '';
    if (!e.consentido) razon = 'sin permiso';
    else if (e.entorno !== 'piloto') razon = 'entorno separado';
    else if (!e.id || !d || e.catalogo !== d.catalogo || !d.enlaces.includes(e.articulo))
      razon = 'inconsistente';
    else if (ids.has(e.id)) razon = 'reenvío';
    else if (e.tipo !== 'intento') razon = 'no es una petición del lector';
    else if (inicio.has(e.decisionId)) razon = 'salto posterior';
    else {
      inicio.add(e.decisionId);
      aceptados.push({id:e.id, falta:!e.disponible, acierto:d.top5.includes(e.articulo)});
    }
    if (e.id) ids.add(e.id);
    if (razon) excluidos.push(razon);
  }
  return {aceptados, excluidos};
}
// Un punto porcentual = 0,01. El orden de los controles importa.
function puerta(x){
  if (!x.datos || !x.compatible || !x.integro || !x.pruebaOffline) return 'BLOQUEAR';
  if (!x.ventanaNueva || !x.suficiente || !x.comparable) return 'ESPERAR';
  if (x.delta5 < 0 || x.peorSegmento < -0.02 || x.deltaBytesInutiles > 0.01) return 'RECHAZAR';
  if (x.delta5 < 0.01 || x.limiteInferior <= 0) return 'ESPERAR';
  return 'PROPONER PILOTO';
}
function elegir(anterior,nueva) {
  return nueva && nueva.firma && nueva.huella && nueva.compatible && nueva.pruebaLocal
    ? nueva.id : anterior;
}
const base = {id:'e1',decisionId:'d1',entorno:'piloto',consentido:true,catalogo:'c1',
  articulo:'Chile',tipo:'intento',disponible:false};
const dec = new Map([['d1',{catalogo:'c1', enlaces:['Bolivia','Chile'],top5:['Bolivia']}]]);
const lote = [base,{...base},{...base,id:'e2',tipo:'precarga'},
  {...base,id:'e3',entorno:'demo'}, {...base,id:'e4',articulo:'Bolivia',disponible:true},
  {...base,id:'e5',consentido:false},{...base,id:'e6',catalogo:'c2'}];
let r=filtrar(lote,dec);
assert(r.aceptados.length===1 && r.aceptados[0].falta && !r.aceptados[0].acierto,'petición ausente');
assert(r.excluidos.join('|')==='reenvío|no es una petición del lector|entorno separado|salto posterior|sin permiso|inconsistente','filtrado');
let ref={datos:true,compatible:true,integro:true,pruebaOffline:true,ventanaNueva:true,
  suficiente:true,comparable:true,delta5:.014,peorSegmento:-.003,deltaBytesInutiles:0,limiteInferior:.003};
const tests=[
  [{datos:false},'BLOQUEAR'],[{pruebaOffline:false},'BLOQUEAR'],
  [{ventanaNueva:false},'ESPERAR'],[{suficiente:false},'ESPERAR'],
  [{delta5:67/7549},'ESPERAR'],[{delta5:-.003},'RECHAZAR'],
  [{peorSegmento:-.04},'RECHAZAR'],[{deltaBytesInutiles:.02},'RECHAZAR'],
  [{limiteInferior:-.002},'ESPERAR'],[{},'PROPONER PILOTO']
];
for(let [datos,salida] of tests)assert(puerta({...ref,...datos})===salida,salida);
const v2={id:'v2',firma:true,huella:true,compatible:true,pruebaLocal:true};
assert(elegir('v1',v2)==='v2','actualización');
assert(elegir('v1',{...v2,huella:false})==='v1','conservar');
assert(elegir('v1',null)==='v1','sin conexión');
console.log('OK · 2 comprobaciones de eventos, 10 decisiones y 3 cambios de versión.');
console.log(r);

if(process.argv.includes('--historico')){
const read=f=>require('node:fs').readFileSync(f,'utf8');
const W=read('paths_finished.tsv'),L=read('links.tsv'),C=read('categories.tsv');
const log=x=>console.log(JSON.stringify(x,null,2));
function km(X,k) {
  const D=X[0].length, n=X.length;
  const dist=(x,y)=>{let s=0;for(let j=0;j<D;j++) s+=(x[j]-y[j])**2;return s};
  let best=Infinity, labels;
  for(let seed=1;seed<=4;seed++){
    let z=seed*1337, rnd=()=>((z=(Math.imul(z,1664525)+1013904223)>>>0)/4294967296);
    let C=[X[Math.floor(rnd()*n)]], ds=X.map(()=>Infinity);
    while(C.length<k){
      ds=X.map((x,i)=>Math.min(ds[i],dist(x,C.at(-1))));
      let v=ds.reduce((a,b)=>a+b)*rnd();
      C.push(X[ds.findIndex(y=>(v-=y)<=0)]);
    }
    let L=X.map(()=>-1),loss;
    for(let it=0;it<32;it++){
      let changed=false, sums=C.map(()=>new Float64Array(D)), N=C.map(()=>0);loss=0;
      X.forEach((x,i)=>{
        let min=Infinity,g=0;
        C.forEach((c,j)=>{let d=dist(x,c);if(d<min){min=d;g=j}});
        if(L[i]!==g)changed=true;
        L[i]=g;N[g]++;loss+=min;
        for(let j=0;j<D;j++)sums[g][j]+=x[j];
      });
      if(!changed)break;
      C=sums.map((x,i)=>N[i]?x.map(v=>v/N[i]):C[i]);
    }
    if(loss<best){best=loss;labels=L}
  }
  return labels;
}
const lines=s=>s.trim().split(/\r?\n/).slice(1).map(x=>x.trimEnd().split('\t'));
const W0=lines(W),L0=lines(L),C0=lines(C);
const graph=new Map(), cats=new Map(), catid=new Map();
for(let [a,b] of L0){if(!graph.has(a))graph.set(a,new Set);graph.get(a).add(b)}
for(let [a,c] of C0){
 let f=c.split('.')[1];if(!catid.has(f))catid.set(f,catid.size);
 if(!cats.has(a))cats.set(a,new Float64Array(1+15));
 cats.get(a)[catid.get(f)]=1;
}
let articles=[...cats.keys()].sort(),X=articles.map(a=>cats.get(a));
let raw=W0.map(([h,t,d,p,r])=>{let z=p.split(';');return {t:+t,a:z[0],b:z[1],g:z.at(-1),z}});
raw.sort((u,v)=>u.t-v.t);
let ok=raw.filter(({a,b,g,z})=>z.length>=3&&b!=='<'&&a!==g&&b!==g&&b!==a&&graph.get(a)?.has(b));
const valT=raw[Math.floor(raw.length*.7)].t,testT=raw[Math.floor(raw.length*.85)].t;
let train=ok.filter(x=>x.t<valT),val=ok.filter(x=>x.t>=valT&&x.t<testT),test=ok.filter(x=>x.t>=testT);
log({rows:raw.length,back:raw.filter(r=>r.z.includes('<')).length,short:raw.filter(r=>r.z.length<3).length,links:L0.length,cat:C0.length,classes:catid.size,topics:cats.size,starts:graph.size,kept:ok.length,valT,testT,splits:[train.length,val.length,test.length],unknown:test.filter(r=>!cats.has(r.g)).length});

const labels=km(X,20), group=new Map(articles.map((a,i)=>[a,labels[i]]));
function fit(rows){
 const h=new Map(),p=new Map(),m=new Map(),c=new Map(),f=new Map(),cl=new Map();
 const add=(t,x)=>t.set(x,(t.get(x)||0)+1);
 for(let {a,b,g,z} of rows){
 add(h,a+'|'+b);add(p,b);add(m,a+'|'+g+'|'+b);add(cl,a+'|'+group.get(g)+'|'+b);
 for(let v of new Set(z.slice(0,-1).filter(x=>x!=='<'&&x!==g))){add(c,g+'|'+v);add(f,v)}
 }
 return (a,g,v)=>Math.log(1+(h.get(a+'|'+v)||0))+Math.log(1+8*(m.get(a+'|'+g+'|'+v)||0))+Math.log(1+8*Number(!!graph.get(v)?.has(g)))+Math.log(1+32*(c.get(g+'|'+v)||0)/Math.sqrt(1+(f.get(v)||0)))+Math.log(1+(cl.get(a+'|'+group.get(g)+'|'+v)||0))+(p.get(v)||0)/1e6;
}
const K=[train,...[100,500,1000,2500,5000,7535].map(n=>train.concat(val.slice(0,n))),train.concat(...Array(20).fill(val))];
const scores=K.map(fit);
const output=K.map((r,i)=>({rows:r.length,top1:0,top3:0,top5:0,top10:0,win:0,loss:0,groups:[0,0,0,0]}));
test.forEach(({a,g,b},i)=>{
 let choices=[...graph.get(a)].filter(v=>v!==a&&v!==g);
 let ranks=scores.map(fn=>{let y=fn(a,g,b),n=1;for(let v of choices){let x=fn(a,g,v);if(x>y||(x===y&&v<b))n++}return n});
 ranks.forEach((r,j)=>{let o=output[j];for(let n of [1,3,5,10])o['top'+n]+=+(r<=n);o.win+=+(r<=5&&ranks[0]>5);o.loss+=+(r>5&&ranks[0]<=5);o.groups[Math.floor(4*i/test.length)]+=+(r<=5)})
});
log(output);
for(let [a,g] of [['Peru','Lake_Titicaca'],['Peru','Machu_Picchu']]){
 let opt=[...graph.get(a)].filter(v=>v!==a&&v!==g);
 log({a,g,orders:[0,6,7].map(j=>opt.slice().sort((u,v)=>scores[j](a,g,v)-scores[j](a,g,u)||(u<v?-1:1)).slice(0,5))})
}
}

```
