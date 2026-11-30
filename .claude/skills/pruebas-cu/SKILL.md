---
name: pruebas-cu
description: Ejecuta y documenta las pruebas del capítulo 9 (caja negra y caja blanca) de un caso de uso de la Beca Comedor UAGRM con el mismo método que usó Mauro para sus 13 CU, sobre el código real de ComedorUAGRM. Úsala cuando el usuario pida hacer, ejecutar o documentar las pruebas de uno o varios CU (p. ej. «haz las pruebas del CU-13», «caja negra del CU-10», «sigue con la caja blanca»).
---

# Pruebas de un CU (cap. 9) con el método de Mauro

Argumento: uno o varios CU y opcionalmente el tipo (`caja negra`, `caja blanca` o ambos, por defecto ambos). Procesar **un CU a la vez**.

## Contexto fijo

- **Documento** (este repo): `secciones/11_capitulo9_pruebas/` → `03_pruebas_realizadas.tex` (tabla resumen `tab:cn_resumen`), `03a_caja_negra.tex` (9.3.1), `03b_caja_blanca.tex` (9.3.2). Macros del grafo: `config/grafos_cb.tex`. Reglas de formato: `AGENTS.md`.
- **Software**: `C:\Users\PC\Documents\ComedorUAGRM`. Aquí **sí se escriben archivos** (pruebas y evidencia), como hizo Mauro, pero en la rama `leonel` del software (nunca en `main`); commits `test[REPO]:`, `test[BACK]:`, `docs[DOCS]:` (commitlint del repo). No tocar código de producción: si una prueba revela un error, se anota como hallazgo y se avisa al usuario.
- **Reparto**: Mauro (A) ya probó CU-01, 04, 05, 06, 07, 08, 12, 14, 15, 19, 20, 21, 22. Leonel (B): **CU-02, 03, 09, 10, 11, 13, 16, 17, 18, 23, 24, 25, 26**.
- **Fuente de lo esperado**: el detalle del CU en `secciones/07_capitulo5_requisitos/04_detalle_casos_uso.tex` (ya alineado con el código), `ComedorUAGRM/docs/CasosDeUso/CUxx.md` (criterios de aceptación CAxx) y `docs/errors/`.
- **Referencias de Mauro** (copiar estructura y tono): `docs/pruebas-caja-negra/CU05 - Auditar y adjudicar becas.md`, `tests/e2e/caja-negra/cu05.spec.ts` y `util.ts`, `AdjudicacionServiceCajaBlancaTest.java`, y en el documento el `\paragraph` de CU-05 en `03a_caja_negra.tex` y en `03b_caja_blanca.tex`. Plan de alcance de Mauro: `plan_caja_blanca_9_3_2.md`.

## 1. Caja negra (9.3.1)

### 1.1 Preparar el entorno (una vez por sesión)
1. Docker Desktop encendido → en `ComedorUAGRM`: `docker compose up -d` (API `http://localhost:8080`, perfil `dev`). El backend compila dentro del contenedor (~1,5 min); esperar con `curl --retry` a `/actuator/health` (401 = arriba).
   En esta máquina el puerto 80 suele estar retenido (Docker/`wslrelay`) y el `proxy` no lo publica: usar la web del servidor de Vite, `WEB_URL=http://localhost:5173` (la web llama a la API directo y el backend acepta ese origen por CORS). Un proxy en otro puerto **no** sirve (CORS).
2. Datos sembrados `[PRUEBA]` (`DatosPruebaEscenarios`): E01 abierta (borrador, pendiente, devuelta, calificadas), E02–E05 (cerradas en distintas etapas), E06 publicada con adjudicados **sin** beca, E07 padrón mixto con candidato de reemplazo, E08 becas vigentes con asistencias y sin planillas ni cotejos. Cuentas (clave `123123123`): `admin@dubss.com`, `directivo@dubss.com`, `postulante.finalista@prueba.local`, `personal.comedor@prueba.local`, `becado.vigente|suspendido|baja@prueba.local`, `postulante.N@prueba.local`.
3. Las pruebas **modifican** la base. Para repetir desde cero: `docker compose down -v` y volver a levantar (pedir confirmación al usuario: borra los datos locales).
4. Si algo del entorno falla (p. ej. MinIO, ver el hallazgo de CU-08 de Mauro en `docs/pruebas-caja-negra/README.md`), se corrige el entorno, no el código, y se anota.

### 1.2 Diseñar los casos
- **2 a 4 casos por CU**: A = flujo principal; B, C… = los alternativos o excepciones más representativos (validación de datos, regla de negocio con su `ERR_xxx`, restricción de estado o de rol). Elegir el escenario `[PRUEBA]` que deja el sistema en la precondición; preferir casos que no dependan del orden si es posible.
- **CU sin pantalla propia** (CU-03, CU-18): se prueban desde la pantalla que los dispara (CU-02 para el envío y el rechazo; la consulta «Precalificación con IA» para el puntaje) y se explica en la descripción.
- **CU solo móvil** (CU-10 «Registrar asistencia»): la web no tiene esa pantalla. Opción preferida: compilar la app Flutter para web (`projects/mobile`, `flutter build web`, servirla y apuntarla a la API local) y capturarla con Playwright en un viewport de teléfono; si no se puede, usar `flutter test integration_test` con capturas o un emulador. Avisar al usuario de la opción elegida antes de seguir.

### 1.3 Ejecutar con Playwright
- Spec en `tests/e2e/caja-negra/cuNN.spec.ts` con el estilo de Mauro: `login()`, `cap(page, 'CUNN', 'A-inicial')`, `anotar(CU, ...)` para guardar lo observado en `docs/pruebas-caja-negra/capturas/CUNN/observado.txt`, nombres de test `CUNN-A ...`. Reutilizar `util.ts` (agregar las cuentas nuevas a `USUARIOS` si hacen falta).
- Si el CU genera un PDF (CU-09), descargarlo y guardarlo junto a las capturas.
- Antes de escribir el spec, explorar la pantalla con `caja-negra/explorar.spec.ts` (no versionado): `RUTA=/x CUENTA=correo CLICK="texto del botón" WEB_URL=http://localhost:5173 npx playwright test -c playwright.cn.config.ts explorar` vuelca campos, ids y textos. Los selectores de base-ui son `button:has-text("Selecciona ...")` + `getByRole('option')`; esperar `networkidle` y unos segundos (Vite compila en la primera carga).
- Correr: en `tests/e2e`, `WEB_URL=http://localhost:5173 npx playwright test -c playwright.cn.config.ts cuNN` (instalar navegadores con `npx playwright install chromium` si faltan). Revisar **cada captura** con Read antes de darla por buena.

### 1.4 Documentar en el software
`docs/pruebas-caja-negra/CUNN - <nombre>.md` con la tabla de 11 campos de la sección 9.2.1 (igual que CU05.md): Nombre, Descripción, Precondición, Datos de entrada, Condición de ejecución, Captura inicial, Pasos, Resultado esperado, **Resultado obtenido (transcripción de lo observado, no lo esperado)**, Captura final, Resultado de prueba. Actualizar el `README.md` de esa carpeta con una sección «Persona B» (fecha de ejecución, tabla de resultados, hallazgos y datos que cambiaron).

### 1.5 Pasar al documento
- **Script:** `python scripts/pruebas_cn_a_latex.py "<ruta del CUNN.md del software>"` hace todo lo de abajo (copia y numera las capturas, inserta o reemplaza el `\paragraph` del CU en orden y actualiza `tab:cn_resumen`). Revisar el resultado compilado.
- Imágenes: copiar las capturas a `images/` como `.jpg` con el número siguiente al último (`ls images | sort -n | tail`; Mauro terminó en `246_CN_CU-22_...`). Nombre: `NNN_CN_CU-XX_<Caso>_<nombre>.jpg`.
- En `03a_caja_negra.tex`, un `\paragraph{CU-XX. Nombre.}\label{sec:cn_cuXX}` por CU, **en orden numérico entre los de Mauro**, con una longtable por caso copiando exactamente la estructura de la de CU-05 (`\refstepcounter{table}\label{tab:cn_cuXX_a}`, `\addcontentsline`, minipage con `\fcolorbox` para cada captura, veredicto `\textcolor{green!45!black}{\textbf{CORRECTO}}` o `\textcolor{red!70!black}{\textbf{INCORRECTO}}`).
- Agregar la fila del CU a `tab:cn_resumen` en `03_pruebas_realizadas.tex`, en orden, y recalcular el total.

## 2. Caja blanca (9.3.2)

### 2.1 Elegir las funciones
- Solo backend (`projects/backend/comedor-uagrm-core`). Métodos de **servicio** que implementan los flujos del CU (los que llaman sus controladores) y los auxiliares con lógica de ramas. Si un método solo delega, se analiza el que tiene la lógica. Normalmente 1 por CU; 2 si el CU tiene dos flujos fuertes (p. ej. CU-13 crear + abrir).
- Contar V(G) a mano: decisiones (`if`, `for`, `while`, `case`, `catch`, `&&`, `||`, ternario) + 1; `orElseThrow` no cuenta. Si V(G) > 10, proponer al usuario partirlo en un auxiliar o elegir otro método.

### 2.2 Escribir y correr las pruebas JUnit
- `src/test/java/.../<paquete del servicio>/<Servicio>CajaBlancaTest.java`, con el estilo de `AdjudicacionServiceCajaBlancaTest`: dependencias con `mock(...)`, constructor real del servicio, un `@Test` por **camino básico factible** (`c1_...`, `c2_...`), comentario de clase con el método, la lista de caminos y cuáles no son factibles y por qué.
- Correr con JDK 21: `JAVA_HOME="C:/Program Files/Java/jdk-21"`, en `projects/backend/comedor-uagrm-core`: `./mvnw -q test -Dtest='<Servicio>CajaBlancaTest'`. Todos deben pasar; anotar fecha y resultado.

### 2.3 Documentar en el documento
Escribir el bloque en un `.tex` aparte (cabecera `% ===` / `% CU-XX. ...: Servicio.metodo` / `% ===` y `\paragraph{9.3.2.0. ...}`) y correr `python scripts/pruebas_cb_insertar.py <bloque.tex>`: lo inserta en orden, renumera los `9.3.2.N` y actualiza el total de caminos de la cabecera. Modelo completo: el bloque de CU-13 (dos funciones, ciclos con nodos de decisión).
En `03b_caja_blanca.tex`, `\paragraph{9.3.2.N. Caso de uso: <nombre> (CU-XX).}` en orden numérico (renumerar los `9.3.2.N` de Mauro que queden después). Por función, exactamente como CU-05:
1. Párrafo con el método, sus decisiones numeradas y V(G).
2. Figura `lstlisting` con la ruta del archivo en las dos primeras líneas y `// N` al final de cada línea (código abreviado con «...»), `\label{fig:cod_cuXX}`.
3. Figura TikZ del grafo con los estilos de `config/grafos_cb.tex` (`cgi` Inicio, `cgs` secuencial, `cgp` decisión, `cgf` final «F»; aristas `fca` con V/F), nota con $V(G)=A-N+2$ y $V(G)=P+1$, `\label{fig:gf_cuXX}`.
4. Longtable «Camino / Entrada / Salida / Resultado» (`\label{tab:cb_cuXX}`), entradas con V/F/«?», caminos no factibles con «---» y el motivo, y la nota con el RF, V(G), el nombre de la clase de prueba y la fecha de ejecución.
Actualizar el comentario de cabecera del archivo (cantidad de caminos y funciones).

## 3. Cierre de cada CU
1. Compilar: `pdflatex -interaction=nonstopmode main.tex` dos veces (+ `biber --winunicode main` si cambian citas); sin errores ni `??`. Restaurar `main.pdf` (`git checkout -- main.pdf`), que no se versiona por CU.
2. Commits: en el software (rama `leonel`) `test[REPO]: Pruebas E2E de caja negra del CUNN`, `docs[DOCS]: Casos de prueba de caja negra del CUNN`, `test[BACK]: Pruebas de caja blanca de <Servicio.metodo> (CUNN)`; en el documento `docs[DOCS]: Pruebas de caja negra y caja blanca del CUNN`. Sin push salvo pedido.
3. Reportar: casos y veredictos, caminos y resultado de JUnit, hallazgos (errores del sistema o del entorno) y lo que quedó pendiente. Un caso «Incorrecto» se documenta tal cual: **nunca** se maquilla el resultado obtenido.
