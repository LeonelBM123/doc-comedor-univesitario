# Datos institucionales por confirmar con la DUBSS

Registro de respaldo (30/11/2026). Antes de esta fecha el documento decía «por definir con la DUBSS» en 29 lugares,
que corresponden a los 15 datos de abajo. Se reformularon como **parámetros configurables por la DUBSS** o como
**propuestas del equipo sujetas a validación de la DUBSS** (opción 2), sin inventar valores institucionales.
Si la DUBSS entrega los valores reales, reemplazar el texto en los lugares indicados.

Rutas relativas a `secciones/`. Los números de línea son los de antes de la reformulación (pueden moverse unas líneas).

## Reglas de la convocatoria

| # | Dato | Valor actual en el sistema | Dónde aparece | Pregunta para la DUBSS |
| --- | --- | --- | --- | --- |
| 1 | Número de cupos (becas disponibles) | Lo carga el Administrador en cada convocatoria | `05_capitulo4_ieee830/03_requisitos_especificos.tex:246` (RF-08); `07_capitulo5_requisitos/04_detalle_casos_uso.tex:404, 1059`; `09_capitulo7_diseno/03b_volumen.tex:215`; `12_capitulo10_costos_riesgos_seguridad/02_riesgos.tex:40` | ¿Cuántas becas hay por gestión? (el documento cita ~900, variable según presupuesto) |
| 2 | Puntaje mínimo para adjudicar (de 0 a 100) | Lo carga el Administrador en cada convocatoria | mismos lugares que el dato 1; `03b_volumen.tex:216` | ¿Hay un puntaje mínimo oficial? ¿Cuál? |
| 3 | Plazo, lugar y horario de entrega de la documentación física de los finalistas | Lo define el Administrador al notificar (CU-21) | `04_detalle_casos_uso.tex:585, 1748`; `03b_volumen.tex:602` | ¿Cuántos días hábiles tienen los finalistas? ¿Dónde y en qué horario entregan? |
| 4 | Plazo para corregir una postulación devuelta | Sin plazo propio en el sistema | `04_detalle_casos_uso.tex:342` | ¿Cuánto tiempo tiene el postulante para corregir? |
| 5 | Condiciones de elegibilidad | Solo se verifica que la cuenta sea de un postulante activo y que la convocatoria esté abierta | `03_requisitos_especificos.tex:382` (RF-13); `04_detalle_casos_uso.tex:1479, 1494` | ¿Requisitos para postular? (estar matriculado, materias aprobadas, no tener otra beca, etc.) |
| 6 | Qué se puede modificar de una convocatoria ya publicada | Restricciones propuestas por el equipo (p. ej. la gestión solo cambia en «borrador») | `04_detalle_casos_uso.tex:1088` | ¿Qué cambios se permiten después de abrir la convocatoria? |

## Documentos

| # | Dato | Valor actual en el sistema | Dónde aparece | Pregunta para la DUBSS |
| --- | --- | --- | --- | --- |
| 7 | Tipos de documentos requeridos | Catálogo configurable por convocatoria (p. ej. «Carnet de identidad», «Certificado de ingresos») | `03b_volumen.tex:246` | ¿Lista oficial de documentos y cuáles son obligatorios? |
| 8 | Formatos y tamaño de los archivos | PDF, JPEG y PNG; hasta 5 MB por archivo; hasta 5 archivos por documento | `03_requisitos_especificos.tex:328` (RF-11); `04_detalle_casos_uso.tex:1309` | ¿Algún formato o límite distinto? |

## Modelo de preselección con IA

| # | Dato | Valor actual en el sistema | Dónde aparece | Pregunta para la DUBSS |
| --- | --- | --- | --- | --- |
| 9 | Ponderaciones de las variables (suman 100) | Versión inicial v1.0 (migración `V20261121100000__sembrar_modelo_preseleccion_v1_0.sql`): ingresos familiares 28, dependientes 12, procedencia 10, patrimonio 9, estado de vulnerabilidad 7, promedio académico 0, dependencia económica 10, ocupación de quien sostiene 8, discapacidad 10, hijos 6. Las cambia el Administrador (CU-26) | `03_requisitos_especificos.tex:597` (RF-21); `04_detalle_casos_uso.tex:2162`; `03b_volumen.tex:501` | ¿Qué peso tiene cada factor en la política de la DUBSS? |
| 10 | Catálogos de «estado de vulnerabilidad» y de «patrimonio» | Vulnerabilidad: Sin situación especial, Hogar monoparental, Persona con discapacidad en el hogar, Ingresos irregulares, Dependiente de otro familiar. Patrimonio: Sin vivienda propia, Vivienda propia, Vivienda alquilada, Vivienda en anticrético (`OpcionesSocioeconomicas.java`) | `03b_volumen.tex:341, 342` | ¿Son las categorías del formulario oficial? ¿Faltan otras? |
| 11 | Tratamiento de las postulaciones que la IA rechaza tres veces | Quedan marcadas para revisión y el reintento automático deja de tomarlas | `04_detalle_casos_uso.tex:262` | ¿Qué debe hacer el personal con ellas? |

## Seguridad y formatos

| # | Dato | Valor actual en el sistema | Dónde aparece | Pregunta para la DUBSS |
| --- | --- | --- | --- | --- |
| 12 | Escala de bloqueo por intentos fallidos | 5 intentos; bloqueos de 5 min, 15 min, 1 h y 24 h (`UsuarioService.DURACIONES_BLOQUEO`, constante en el código) | `03_requisitos_especificos.tex:48` (RF-01); `04_detalle_casos_uso.tex:92` | ¿Política de seguridad institucional distinta? |
| 13 | Formato oficial del acta de adjudicación | Formato propuesto por el equipo | `04_detalle_casos_uso.tex:645` (CU-08) | ¿Hay un modelo de acta oficial? (encabezado, firmas, contenido) |
| 14 | Formato de la planilla de asistencia | Formato propuesto; periodo de hasta 31 días | `04_detalle_casos_uso.tex:729` (CU-09) | ¿Modelo oficial de planilla? ¿Solo días hábiles? |
| 15 | Formato de la etiqueta de la gestión (p. ej. «2026-II») | Texto libre de hasta 20 caracteres | `03b_volumen.tex:181` | ¿Cómo nombra la DUBSS cada gestión? |

**Corregido (ya no está por definir):** el formato del registro universitario (`03b_volumen.tex:152`). El sistema ya
exige 9 dígitos sin empezar por 0 (`RegistroRequest`), así que el documento ahora dice eso.
