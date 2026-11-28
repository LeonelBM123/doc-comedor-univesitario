---
name: alinear-cu
description: Alinea un caso de uso del documento de grado (Beca Comedor UAGRM) con lo que realmente hace el software ComedorUAGRM, con el mismo método que usó Mauro en sus commits «Alinear CUxx con el código». Úsala cuando el usuario pida actualizar, alinear o corregir uno o varios CU (p. ej. «alinea el CU-13», «sigue con el CU-10») para que la documentación coincida con el software.
---

# Alinear un CU del documento con el software

Argumento: uno o varios CU (`CU-13`, `13`, `CU-02 y CU-17`). Procesar **un CU a la vez**, de punta a punta, y hacer un commit por CU (o por un par de CU muy relacionados).

## Contexto fijo

- Documento (este repo): LaTeX, APA 7, reglas en `AGENTS.md` y `CLAUDE.md`. Español académico formal.
- Software: `C:\Users\PC\Documents\ComedorUAGRM` (**solo lectura**: nunca editar ese repo desde esta skill).
- Reparto (`plan_desarrollo_tareas.md`):
  - Mauro (Persona A), **ya alineados**: CU-01, 04, 05, 06, 07, 08, 12, 14, 15, 19, 20, 21, 22.
  - Leonel (Persona B), **por alinear**: CU-02, 03, 09, 10, 11, 13, 16, 17, 18, 23, 24, 25, 26.
- Ejemplos de referencia (copiar su estilo): `git show 029b2c8` (CU-06), `git show 8449dfd` (CU-05), `git show 2b4b6b3` (CU-08 y CU-22), `git show d70f21c` (CU-01 y CU-15).

## 1. Leer las fuentes (en este orden)

En `C:\Users\PC\Documents\ComedorUAGRM\docs\`:

1. `CasosDeUso/CUxx - <nombre>.md`: flujo principal, alternativos con HTTP + `ERR_xxx`, reglas de negocio, postcondiciones y criterios de aceptación. **Es la fuente principal del 5.4.**
2. `Implementacion/CUxx - <nombre>.md`: «Flujo real implementado», la tabla **«Diferencias con los diagramas»** y «Especificación de cada diagrama afectado» (dice qué imagen rehacer y con qué mensajes y clases). **Es la fuente principal del 6.2, de los diagramas y de los datos.**
3. `errors/<módulo>/ERRORES_*.md`: confirmar el código y el HTTP de cada error que se cite.
4. Ante una duda o contradicción entre los `.md`, manda el **código** (`projects/backend/...`, web, móvil, `comedor-uagrm-ia`) y las migraciones SQL. Si una fuente dice «sin implementar» y `docs/REPARTO.md` dice `[x]`, comprobarlo en el código.

Leer también la sección actual del CU en el documento antes de editarla.

## 2. Dónde se edita (lista de verificación por CU)

| # | Qué | Archivo | Siempre |
|---|---|---|---|
| a | Detalle del CU (tabla longtable del 5.4) | `secciones/07_capitulo5_requisitos/04_detalle_casos_uso.tex` (`\label{sec:cap5_cuNN}`) | Sí |
| b | Párrafo de análisis del 6.2 | `secciones/08_capitulo6_analisis/02_analisis_casos_uso.tex` (`sec:cap6_analisis_cuNN`) | Sí |
| c | Párrafo de diseño del 7.4 (secuencia) | `secciones/09_capitulo7_diseno/04_disenar_caso_uso.tex` (`sec:cap7_disenar_cuNN`) | Si cambió el flujo |
| d | RF asociado (tabla ¿Quién?/¿Qué?/¿Por qué? + criterios) | `secciones/05_capitulo4_ieee830/03_requisitos_especificos.tex` | Si el RF contradice al software |
| e | Datos: diseño, mapeo, volumen | `secciones/09_capitulo7_diseno/03_diseno_datos.tex`, `03a_mapeo.tex`, `03b_volumen.tex`, `diseno_base_de_datos.md`, `scripts/beca_comedor_postgresql.sql` | Si hay tablas, columnas, enums o checks nuevos según las migraciones |
| f | Diagramas (imágenes) | `images/` (ver §4) | Si `Implementacion/CUxx.md` lo indica |
| g | Trazabilidad | `CLAUDE.md` §6 y `casos_de_uso_filtrados.md` | Solo si cambian el nombre del CU, las relaciones o el RF |

Antes de terminar, buscar otras menciones del CU que queden contradichas: `grep -rn "CU-NN" secciones/` (manual de usuario, pruebas, etc.) y avisar al usuario de lo que encuentres, sin reescribir capítulos ajenos sin preguntar.

## 3. Cómo redactar el 5.4 (estilo de Mauro)

- **No tocar la estructura** de la tabla (figura de contexto, `\refstepcounter`, longtable, filas Propósito / Descripción / Actores / Actor Iniciador / Precondición / Proceso / Postcondición / Excepciones, entornos `cupasos` y `cuvin`). Solo cambia el contenido de las celdas.
- **Flujo principal:** los pasos reales del software (botones, campos, qué muestra el sistema), en la forma «El <Actor> …» / «El sistema …». Sin nombres de clases ni de endpoints.
- **Flujos alternativos:** `A<n> (paso <k>): si …, el sistema … (<HTTP>, ERR\_XXX\_NN).` Hay que escapar el guion bajo: `ERR\_ASI\_01`. Renumerar los pasos y las referencias «(paso k)» si cambian.
- **Descripción:** sumar las reglas visibles (límites, por ejemplo «hasta 500 caracteres»; paginación; quién recibe el aviso; qué se registra en la bitácora). Conservar la frase final «Respalda el RF-NN.» y las relaciones «include»/«extend» con la numeración vigente (CLAUDE.md §6).
- **Postcondición y Excepciones:** que coincidan con lo que hace el software (por ejemplo, «no se anota en la bitácora» si así es).
- **Decisiones:** lo que el equipo ya decidió en el software se escribe como hecho. Lo que el `.md` marca como «por definir con la DUBSS» se mantiene así. **Nunca inventar** el umbral, los cupos, las ponderaciones ni los formatos institucionales.
- Nomenclatura de estados: la de la BD (`pendiente`, `calificada`, `devuelta`, …), entre comillas latinas «».
- No pasar al 5.4 los criterios de aceptación (CA) ni los detalles internos (índices, nombres de tablas, `@JsonInclude`); esos van al 6.2, al 7.x o a nada.

## 4. 6.2, 7.4 y diagramas

- **6.2:** un párrafo con las clases reales tal como aparecen en `Implementacion/CUxx.md` (View, Controller o Service, entidades), en `\textit{}`. Mantener la figura y su `\label`.
- **Diagramas** de análisis (`images/0xx_Analisis_CUNN_…`), secuencia (`images/1xx_Secuencia_CUNN_…` o `09x_…`), mockup, clases (`090`) y diseño lógico (`091`): seguir **exactamente** la «Especificación de cada diagrama afectado». Se generan en Enterprise Architect con la skill `enterprise-architect` (preguntar al usuario antes de abrir EA). Conservar el mismo nombre de archivo; si cambia la extensión (`.png` ↔ `.jpg`), actualizar el `\includegraphics`.
- Si en esta pasada no se rehacen los diagramas, anotar en el resumen final cuáles quedan pendientes, con su número de imagen.

## 5. Cierre de cada CU

1. Compilar: `pdflatex -interaction=nonstopmode main.tex`, `biber --winunicode main` y otra vez `pdflatex` (hace falta dos veces si cambian las referencias). Revisar en `main.log` que no haya errores nuevos ni `??`.
2. Commit con el formato de Mauro:
   `docs[DOCS]: Alinear CUNN con el código (<2-5 cambios clave separados por comas>)`
   Subir solo los archivos tocados (no los `.aux`, `.log`, etc.). No hacer push salvo que el usuario lo pida.
3. Reportar al usuario en pocas líneas: qué cambió, qué quedó «por definir con la DUBSS», qué diagramas quedan pendientes y cualquier contradicción encontrada en el software (por ejemplo, un `.md` desactualizado).
