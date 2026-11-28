# Diseño de base de datos — Beca Comedor (DUBSS–UAGRM)

Propuesta de modelo relacional (**PostgreSQL**) derivada de los 26 CU vigentes ([`casos_de_uso_filtrados.md`](casos_de_uso_filtrados.md)), los 21 RF ([`03_requisitos_especificos.tex`](secciones/05_capitulo4_ieee830/03_requisitos_especificos.tex)) y el modelo de dominio (CLAUDE.md §3).

> **Borrador para revisión.** No está en `secciones/`. Los datos institucionales no confirmados se marcan **[por definir con la DUBSS]**. Sirve de insumo para el diagrama de clases/ER del Cap. 7 (Diseño) y para las migraciones del backend (Spring Boot).

---

## 1. Criterios de diseño

| Criterio | Decisión |
|---|---|
| Organización | Un esquema lógico por paquete de análisis (P1…P6), mismo agrupamiento de 6.1.1. Se pueden implementar como esquemas PostgreSQL (`cuentas`, `postulacion`, `ia`, `adjudicacion`, `becados`, `reportes`) o como prefijos. |
| Nombres | `snake_case`, singular, en español. PK `id` (`bigint generated always as identity`, uso **interno**). FK `<tabla>_id`. |
| Identificador público | **Toda tabla** tiene `codigo_<tabla>` (**UUID v7**, `uuid`, UQ, NN, default generado). Es el único identificador que viaja a la API y al frontend (web y móvil); la PK `id` y las FK `<tabla>_id` nunca se exponen. Ver §1.1. |
| Autenticación | JWT propio del backend: la contraseña se guarda solo como hash BCrypt (`usuario.password_hash`) y cada sesión (refresh token por dispositivo) se guarda solo como hash SHA-256 en `sesion`. Firebase se usa solo para FCM (notificaciones push). |
| Archivos | Los binarios van en **MinIO** (almacenamiento de objetos compatible con S3); la BD guarda solo la ruta (`storage_path`), tipo y tamaño. |
| Unicidad | `usuario.ci` y `usuario.correo` únicos. Una sola postulación por (postulante, convocatoria). Las unicidades son índices parciales `WHERE eliminado_en IS NULL` (§1.1). |
| Trazabilidad | Todo cambio de estado de postulación y toda acción relevante deja fila en `postulacion_historial` y `bitacora` (append-only). El puntaje se guarda con fecha de cálculo y los puntajes antiguos se conservan. |
| Idempotencia (RNF-03) | `UNIQUE (beca_id, fecha)` en `asistencia`; `UNIQUE (postulante_id, convocatoria_id)` en `postulacion`. Reintentos de la misma petición no duplican filas. |
| Volumen | ~20,000 postulaciones/gestión → índices sobre `(convocatoria_id, estado)` y sobre el puntaje vigente (ver §5). |
| Auditoría de filas | **Toda tabla** tiene `creado_en`, `actualizado_en` y `eliminado_en` (`timestamptz`). El borrado es **lógico** (`eliminado_en` no nulo). Ver §1.1. |

### 1.1. Columnas comunes a todas las tablas

Se agregan a **cada** tabla de §3 (no se repiten en cada ficha ni en los diagramas; las fichas solo listan las columnas propias de la tabla):

| Columna | Tipo | Restricciones | Nota |
|---|---|---|---|
| `codigo_<tabla>` | uuid | UQ, NN, default `uuidv7()` | Ej.: `codigo_usuario`, `codigo_postulacion`, `codigo_beca`. Se genera en el backend (o con `uuidv7()` de PostgreSQL 18+). UUID v7 es ordenable por tiempo, lo que reduce la fragmentación del índice único. |
| `creado_en` | timestamptz | NN, default `now()` | |
| `actualizado_en` | timestamptz | NN, default `now()` | se actualiza en cada `UPDATE` (trigger o `@LastModifiedDate`) |
| `eliminado_en` | timestamptz | NULL | `NULL` = fila activa; con valor = eliminada lógicamente |

Reglas:

- **El frontend nunca usa la PK.** Las rutas y respuestas REST usan el código (p. ej. `GET /postulaciones/{codigo_postulacion}`); el backend lo traduce a `id` al consultar. Esto evita exponer identificadores secuenciales y la enumeración de recursos (IDOR).
- **Borrado lógico.** Ninguna operación de la aplicación hace `DELETE` físico; se registra `eliminado_en`. Las consultas filtran `eliminado_en IS NULL` (p. ej. `@SQLRestriction("eliminado_en IS NULL")` en Hibernate).
- Las restricciones de unicidad que deban respetar el borrado lógico se definen como **índices únicos parciales** `... WHERE eliminado_en IS NULL` (p. ej. `usuario.ci`, `usuario.correo`, `UNIQUE (postulante_id, convocatoria_id)`, `UNIQUE (beca_id, fecha)`). Los índices de §5 también se declaran con ese filtro.
- Tablas *append-only* (`bitacora`, `postulacion_historial`): llevan las columnas por uniformidad, pero `actualizado_en` = `creado_en` y `eliminado_en` permanece siempre `NULL` (sin `UPDATE`/`DELETE` para el rol de la aplicación).
- Tablas con PK compuesta o PK=FK (`postulante`, `respuesta_socioeconomica`, `convocatoria_documento`) también llevan `codigo_<tabla>`; su PK no cambia.
- Los `ON DELETE CASCADE` de §5 se reemplazan por el borrado lógico en cascada hecho en el servicio (misma transacción).

---

## 2. Vista general (entidades y relaciones)

```mermaid
erDiagram
    ROL ||--o{ USUARIO : "tiene"
    USUARIO ||--o| POSTULANTE : "es"
    CARRERA ||--o{ POSTULANTE : "cursa"
    GESTION_ACADEMICA ||--o{ CONVOCATORIA : "contiene"
    CONVOCATORIA ||--o{ CONVOCATORIA_DOCUMENTO : "exige"
    TIPO_DOCUMENTO ||--o{ CONVOCATORIA_DOCUMENTO : "define"
    POSTULANTE ||--o{ POSTULACION : "envia"
    CONVOCATORIA ||--o{ POSTULACION : "recibe"
    POSTULACION ||--|| RESPUESTA_SOCIOECONOMICA : "declara"
    POSTULACION ||--o{ NOTA_ACADEMICA : "registra"
    POSTULACION ||--o{ DOCUMENTO_ADJUNTO : "adjunta"
    TIPO_DOCUMENTO ||--o{ DOCUMENTO_ADJUNTO : "clasifica"
    POSTULACION ||--o{ POSTULACION_HISTORIAL : "historial"
    MODELO_PRESELECCION ||--o{ PARAMETRO_MODELO : "tiene"
    MODELO_PRESELECCION ||--o{ PUNTAJE_POSTULACION : "genera"
    POSTULACION ||--o{ PUNTAJE_POSTULACION : "obtiene"
    CONVOCATORIA ||--o{ LOTE_REPROCESAMIENTO : "reprocesa"
    POSTULACION ||--o| FINALISTA : "puede ser"
    FINALISTA ||--o{ AUDITORIA_EXPEDIENTE : "se audita"
    POSTULACION ||--o| ADJUDICACION : "resulta en"
    CONVOCATORIA ||--o| ACTA_ADJUDICACION : "genera"
    CONVOCATORIA ||--o| PUBLICACION_RESULTADO : "publica"
    ADJUDICACION ||--o| BECA : "origina"
    BECA ||--o{ MOVIMIENTO_BECA : "registra"
    BECA ||--o{ ASISTENCIA : "acumula"
    CONVOCATORIA ||--o{ PLANILLA_ASISTENCIA : "genera"
    PLANILLA_ASISTENCIA ||--o{ COTEJO_ASISTENCIA : "se coteja"
    USUARIO ||--o{ NOTIFICACION : "recibe"
    USUARIO ||--o{ DISPOSITIVO_FCM : "registra"
    USUARIO ||--o{ BITACORA : "ejecuta"
```

---

## 3. Modelo por paquete

Convenciones: **PK** clave primaria · **FK** clave foránea · **UQ** único · **NN** no nulo · `*` columna obligatoria.

### P1 — Cuentas y acceso (CU-01, CU-14, CU-15)

```mermaid
erDiagram
    ROL ||--o{ USUARIO : "tiene"
    USUARIO ||--o| POSTULANTE : "es"
    USUARIO ||--o{ SESION : "abre"
    CARRERA ||--o{ POSTULANTE : "cursa"
    ROL { bigint id PK
          varchar nombre UQ }
    USUARIO { bigint id PK
              varchar ci UQ
              varchar correo UQ
              varchar password_hash
              varchar nombres
              varchar apellidos
              bigint rol_id FK
              boolean activo
              int intentos_fallidos
              int bloqueos_consecutivos
              timestamptz bloqueado_hasta
              varchar restablecimiento_token_hash UQ
              timestamptz restablecimiento_expira_en }
    SESION { bigint id PK
             bigint usuario_id FK
             varchar token_hash UQ
             timestamptz expira_en
             timestamptz revocada_en }
    POSTULANTE { bigint usuario_id PK
                 bigint carrera_id FK
                 varchar registro_universitario
                 varchar telefono }
    CARRERA { bigint id PK
              varchar nombre UQ
              varchar facultad }
```

**`rol`** — catálogo fijo: `POSTULANTE`, `ADMINISTRADOR_DUBSS`, `DIRECTIVO`, `PERSONAL_COMEDOR`. («Usuario del Sistema» es abstracto y no se almacena; «Becado» no es rol: es un `postulante` con `beca` vigente.)

**`usuario`**

| Columna | Tipo | Restricciones | Nota |
|---|---|---|---|
| id | bigint | PK | |
| ci | varchar(20) | UQ, NN | RN: CI único |
| correo | varchar(150) | UQ, NN | RN: correo único |
| password_hash | varchar(100) | NN | hash BCrypt (CU-01); nunca el texto plano |
| nombres, apellidos | varchar(100) | NN | |
| rol_id | bigint | FK→rol, NN | CU-14: asignación de rol |
| activo | boolean | NN, default true | CU-14: desactivar sin borrar |
| intentos_fallidos | int | NN, default 0 | CU-01: intentos fallidos consecutivos |
| bloqueos_consecutivos | int | NN, default 0 | CU-01: define la duración del siguiente bloqueo |
| bloqueado_hasta | timestamptz | NULL | CU-01: fin del bloqueo temporal |
| restablecimiento_token_hash | varchar(64) | UQ (parcial), NULL | CU-15: SHA-256 del token del enlace de restablecimiento vigente (nunca el token); NULL si no hay enlace |
| restablecimiento_expira_en | timestamptz | NULL | CU-15: vencimiento del enlace (60 minutos desde que se pide) |

> La contraseña se guarda **solo como hash BCrypt** (`password_hash`); el bloqueo por intentos fallidos (5 intentos → 5 min, 15 min, 1 h, 24 h; escala por definir con la DUBSS) lo aplica el propio backend con `intentos_fallidos`, `bloqueos_consecutivos` y `bloqueado_hasta`.

**`sesion`** (CU-01: una fila por dispositivo / refresh token)

| Columna | Tipo | Restricciones | Nota |
|---|---|---|---|
| id | bigint | PK | |
| usuario_id | bigint | FK→usuario, NN | dueño de la sesión |
| token_hash | varchar(64) | UQ, NN | SHA-256 del refresh token (nunca el token) |
| expira_en | timestamptz | NN | vencimiento del refresh token |
| revocada_en | timestamptz | NULL | se llena al cerrar sesión o al rotar el token |

Índices: único parcial sobre `token_hash` y de consulta sobre `usuario_id`, con filtro `WHERE eliminado_en IS NULL`.

**`postulante`** (extensión 1:1 de `usuario` solo para rol POSTULANTE)

| Columna | Tipo | Restricciones | Nota |
|---|---|---|---|
| usuario_id | bigint | PK, FK→usuario | |
| carrera_id | bigint | FK→carrera, NN | perfil UAGRM |
| registro_universitario | varchar(20) | NN, UQ | **[formato por definir]** |
| telefono | varchar(20) | NN | datos de contacto (CU-15) |

**`carrera`**: `id`, `nombre` (UQ), `facultad`. Catálogo poblado desde el padrón/perfil UAGRM **[fuente por definir con la DUBSS]**.

> CU-15 (recuperar contraseña) lo resuelve el propio backend (token temporal por correo). El enlace vigente vive en `usuario` (`restablecimiento_token_hash` + `restablecimiento_expira_en`, índice único parcial `WHERE restablecimiento_token_hash IS NOT NULL AND eliminado_en IS NULL`): hay **un solo enlace vigente por cuenta**, pedir otro lo sobrescribe y usarlo lo deja en NULL. Se descartó una tabla aparte `restablecimiento_contrasena` porque no hace falta historial de enlaces (se reabre si la DUBSS pide auditarlos). Al restablecer se actualizan `password_hash`, `intentos_fallidos`, `bloqueos_consecutivos` y `bloqueado_hasta`, y se revocan las sesiones; desde el perfil se actualizan `correo` (todos) y `telefono` (solo `postulante`). El CI no es modificable (RF-10): se controla en la capa de servicio (opcional: trigger que rechace `UPDATE` de `ci`).

---

### P2 — Convocatoria y postulación (CU-13, CU-02, CU-16, CU-17, CU-18, CU-04)

```mermaid
erDiagram
    GESTION_ACADEMICA ||--o{ CONVOCATORIA : "contiene"
    CONVOCATORIA ||--o{ CONVOCATORIA_DOCUMENTO : "exige"
    TIPO_DOCUMENTO ||--o{ CONVOCATORIA_DOCUMENTO : "define"
    POSTULANTE ||--o{ POSTULACION : "envia"
    CONVOCATORIA ||--o{ POSTULACION : "recibe"
    POSTULACION ||--|| RESPUESTA_SOCIOECONOMICA : "declara"
    POSTULACION ||--o{ NOTA_ACADEMICA : "registra"
    POSTULACION ||--o{ DOCUMENTO_ADJUNTO : "adjunta"
    TIPO_DOCUMENTO ||--o{ DOCUMENTO_ADJUNTO : "clasifica"
    POSTULACION ||--o{ POSTULACION_HISTORIAL : "historial"
    GESTION_ACADEMICA { bigint id PK
                        varchar etiqueta UQ }
    CONVOCATORIA { bigint id PK
                   bigint gestion_id FK
                   timestamptz fecha_apertura
                   timestamptz fecha_cierre
                   int cupos
                   varchar estado }
    POSTULACION { bigint id PK
                  bigint postulante_id FK
                  bigint convocatoria_id FK
                  varchar estado
                  timestamptz fecha_envio }
    RESPUESTA_SOCIOECONOMICA { bigint postulacion_id PK
                               numeric ingresos_familiares
                               int dependientes
                               varchar procedencia }
    DOCUMENTO_ADJUNTO { bigint id PK
                        bigint postulacion_id FK
                        bigint tipo_documento_id FK
                        varchar storage_path }
```

**`gestion_academica`**: `id`, `etiqueta` (`varchar(50)`, UQ, p. ej. «2026-II» **[formato por definir]**), `fecha_inicio`, `fecha_fin` (`CHECK (fecha_fin > fecha_inicio)`).

**`convocatoria`** (CU-13)

| Columna | Tipo | Restricciones | Nota |
|---|---|---|---|
| id | bigint | PK | |
| gestion_id | bigint | FK→gestion_academica, NN | |
| nombre | varchar(150) | NN | |
| fecha_apertura / fecha_cierre | timestamptz | NN, CHECK (cierre > apertura) | el sistema solo recibe envíos con convocatoria `ABIERTA` |
| cupos | int | CHECK (cupos > 0) | **[número por definir; ~900 según presupuesto]** |
| puntaje_minimo | numeric(5,2) | CHECK (0–100) | umbral de adjudicación **[por definir con la DUBSS]** |
| cantidad_finalistas | int | CHECK (> 0), nulo | cuántos finalistas se eligen en el CU-05 (propuesta por defecto; solo la ve el Administrador; la escribe el CU-13) |
| estado | enum `estado_convocatoria` | NN | `BORRADOR`, `ABIERTA`, `CERRADA`, `PUBLICADA` (al publicar los resultados, CU-22) |
| creado_por | bigint | FK→usuario | |

Regla: **una sola convocatoria vigente por gestión** → índice único parcial `UNIQUE (gestion_id) WHERE estado = 'ABIERTA'`.

**`tipo_documento`** (catálogo): `id`, `nombre`, `descripcion`. Valores **[por definir con la DUBSS]** (p. ej. carnet, certificado de ingresos…).
**`convocatoria_documento`** (N:M): `convocatoria_id`, `tipo_documento_id`, `obligatorio` (boolean) — PK compuesta. Implementa «documentos requeridos por convocatoria» (RF-08).

**`postulacion`** (CU-02, CU-17, CU-04)

| Columna | Tipo | Restricciones | Nota |
|---|---|---|---|
| id | bigint | PK | |
| postulante_id | bigint | FK→postulante, NN | |
| convocatoria_id | bigint | FK→convocatoria, NN | |
| estado | enum `estado_postulacion` | NN | ver §4 |
| fecha_envio | timestamptz | NULL mientras sea borrador | |
| numero_envios | smallint | NN, default 0 | se incrementa en cada reenvío tras *devuelta* |
| intentos_precalificacion | smallint | NN, default 0 | rechazos del módulo IA (CU-03); se reinicia al reenviar |
| precalificacion_revision_en | timestamptz | NULL | se marca al tercer rechazo: la postulación sigue `pendiente` y el reintento automático deja de tomarla (CU-03, A1) |

- `UNIQUE (postulante_id, convocatoria_id)` → implementa CU-18 (duplicados) y la regla «una postulación por postulante y gestión». Una postulación *devuelta* **se reenvía sobre la misma fila** (no se crea otra); el detalle queda en `postulacion_historial`.
- CU-17 (borrador): estado `borrador` (ver pregunta abierta Q1). Un borrador no se envía al módulo IA.

**`respuesta_socioeconomica`** (1:1 con postulación; formulario del CU-02)

| Columna | Tipo | Nota |
|---|---|---|
| postulacion_id | bigint PK/FK | |
| ingresos_familiares | numeric(12,2) | |
| dependientes | smallint | |
| procedencia | varchar(150) | |
| patrimonio | varchar(255) | descripción o categoría **[por definir]** |
| estado_vulnerabilidad | varchar(50) | categoría declarada **[catálogo por definir]** |
| promedio_academico | numeric(5,2) | **[escala por definir]**; `CHECK` 0–100 (nulo permitido mientras es borrador) |
| datos_extra | jsonb | preguntas del formulario oficial de la DUBSS (FORM-DUBS-001): dependencia económica, ocupación, rango de ingresos, hijos, grupo familiar, vivienda, otro beneficio, discapacidad y comentario |

`CHECK` de rango (migración V20261119): `ingresos_familiares >= 0`, `dependientes >= 0` y `promedio_academico` entre 0 y 100, todos admitiendo nulo para el borrador (CU-17).

**`nota_academica`** (entidad del modelo de dominio): `id`, `postulacion_id` FK, `periodo`, `promedio`. `UNIQUE (postulacion_id, periodo)`.

**`documento_adjunto`** (CU-16)

| Columna | Tipo | Restricciones | Nota |
|---|---|---|---|
| id | bigint | PK | |
| postulacion_id | bigint | FK, NN | |
| tipo_documento_id | bigint | FK, NN | |
| nombre_archivo | varchar(255) | NN | |
| storage_path | varchar(500) | NN | ruta del objeto en MinIO |
| mime_type | varchar(100) | NN | formatos permitidos **[por definir]** |
| tamano_bytes | bigint | CHECK (>= 0) | tamaño máximo **[por definir]** |
| subido_en | timestamptz | NN | |

**`postulacion_historial`** (CU-02, CU-19, CU-20, CU-05; base del estado visible en CU-04)

| Columna | Tipo | Nota |
|---|---|---|
| id | bigint PK | |
| postulacion_id | bigint FK, NN | |
| estado_anterior / estado_nuevo | `estado_postulacion` | |
| usuario_id | bigint FK→usuario | quién cambió el estado (NULL si fue el sistema) |
| motivo | text | obligatorio al devolver, archivar o rechazar; el límite de 500 caracteres lo valida el servicio (CU-19, CU-20 y CU-05 usan el mismo campo) |

---

### P3 — Preselección con IA (CU-03, CU-26)

```mermaid
erDiagram
    MODELO_PRESELECCION ||--o{ PARAMETRO_MODELO : "tiene"
    MODELO_PRESELECCION ||--o{ PUNTAJE_POSTULACION : "genera"
    POSTULACION ||--o{ PUNTAJE_POSTULACION : "obtiene"
    CONVOCATORIA ||--o{ LOTE_REPROCESAMIENTO : "reprocesa"
    MODELO_PRESELECCION ||--o{ LOTE_REPROCESAMIENTO : "usa"
    MODELO_PRESELECCION { bigint id PK
                          varchar version UQ
                          boolean activo }
    PARAMETRO_MODELO { bigint id PK
                       bigint modelo_id FK
                       varchar clave
                       numeric ponderacion }
    PUNTAJE_POSTULACION { bigint id PK
                          bigint postulacion_id FK
                          bigint modelo_id FK
                          numeric puntaje_total
                          timestamptz fecha_calculo
                          boolean vigente }
    LOTE_REPROCESAMIENTO { bigint id PK
                           bigint convocatoria_id FK
                           bigint modelo_id FK
                           varchar estado }
```

**`modelo_preseleccion`**: `id`, `version` (`varchar(50)`, UQ), `descripcion`, `activo` (boolean; solo uno `true` → índice único parcial), `creado_por`.
**`parametro_modelo`** (CU-26): `id`, `modelo_id` FK, `clave` varchar(60), `ponderacion` numeric(5,2) NN con `CHECK` entre 0 y 100, `valor` jsonb. `UNIQUE (modelo_id, clave)`. Una fila por cada una de las diez variables del modelo; las ponderaciones de una versión suman 100 (lo valida el servicio). Valores **[por definir con la DUBSS]**; la migración V20261121 siembra la versión `v1.0` con el criterio inicial del equipo.

**`puntaje_postulacion`** (CU-03) — **historial de puntajes** (RF-03, RF-21: se conserva el anterior)

| Columna | Tipo | Restricciones | Nota |
|---|---|---|---|
| id | bigint | PK | |
| postulacion_id | bigint | FK, NN | |
| modelo_id | bigint | FK, NN | versión que lo calculó |
| puntaje_total | numeric(5,2) | CHECK (0–70) | puntaje de la IA (máx. 70); el total de 100 se completa con `auditoria_expediente.puntaje_academico` (0–30) |
| detalle | jsonb | | desglose por variable (explicabilidad ante auditoría) |
| fecha_calculo | timestamptz | NN | trazabilidad |
| vigente | boolean | NN | solo un `true` por postulación → `UNIQUE (postulacion_id) WHERE vigente` |

> **Decisión (cierra Q3):** la IA aporta hasta **70 puntos** (`puntaje_total` 0–70) y el auditor registra a mano hasta **30 puntos** de rendimiento académico en `auditoria_expediente.puntaje_academico` (CU-07). El total (máx. 100) **no se guarda**: se calcula como IA + académico de la última auditoría.

**`lote_reprocesamiento`** (CU-26): `id`, `convocatoria_id` FK, `modelo_id` FK, `solicitado_por` FK→usuario, `estado` (`PENDIENTE`, `EN_PROCESO`, `COMPLETADO`, `FALLIDO`), `total_postulaciones`, `procesadas` y `fallidas` (avance, default 0), `iniciado_en`, `terminado_en`. Índice único parcial `uq_lote_reprocesamiento_en_curso (convocatoria_id) WHERE estado IN ('PENDIENTE','EN_PROCESO')`: un solo reprocesamiento en curso por convocatoria. El procesamiento masivo es **en lote** (no bloquea el envío; el puntaje individual debe estar en ≤ 5 s, RNF-03).

---

### P4 — Auditoría y adjudicación (CU-05…08, CU-19…22)

```mermaid
erDiagram
    POSTULACION ||--o| FINALISTA : "puede ser"
    FINALISTA ||--o{ AUDITORIA_EXPEDIENTE : "se audita"
    POSTULACION ||--o| ADJUDICACION : "resulta en"
    CONVOCATORIA ||--o| ACTA_ADJUDICACION : "genera"
    CONVOCATORIA ||--o| PUBLICACION_RESULTADO : "publica"
    USUARIO ||--o{ NOTIFICACION : "recibe"
    COMUNICADO ||--o{ NOTIFICACION : "genera"
    FINALISTA { bigint id PK
                bigint postulacion_id FK
                int posicion
                timestamptz notificado_en
                timestamptz documentacion_recibida_en }
    AUDITORIA_EXPEDIENTE { bigint id PK
                           bigint finalista_id FK
                           bigint auditor_id FK
                           varchar resultado }
    ADJUDICACION { bigint id PK
                   bigint postulacion_id FK
                   varchar resultado
                   timestamptz fecha_adjudicacion }
```

**Lista priorizada (CU-06):** no se almacena como tabla; es una consulta ordenada por `puntaje_postulacion.puntaje_total` (vigente) de las postulaciones `calificada` de la convocatoria, paginada. Se apoya en el índice del §5.

**`finalista`** (CU-05/07/21)

| Columna | Tipo | Restricciones | Nota |
|---|---|---|---|
| id | bigint | PK | |
| postulacion_id | bigint | FK, UQ, NN | |
| posicion | int | | lugar en la lista priorizada al momento de seleccionar |
| notificado_en | timestamptz | | push enviado (CU-21) |
| plazo_entrega | date | | **[plazo por definir con la DUBSS]** |
| documentacion_recibida_en | timestamptz | | CU-21: registro de entrega física |

**`auditoria_expediente`** (CU-07): `id`, `finalista_id` FK, `auditor_id` FK→usuario, `resultado` (`VALIDADO`, `OBSERVADO`, `NO_VALIDO`), `puntaje_academico` numeric(5,2) `CHECK` entre 0 y 30 (nulo salvo resultado `VALIDADO`), `observaciones` varchar(500), `fecha_auditoria`, `clave_idempotencia` uuid (nulo; la manda el cliente para que repetir la misma petición no duplique la auditoría; índice único parcial `UNIQUE (finalista_id, clave_idempotencia) WHERE clave_idempotencia IS NOT NULL`). El puntaje total (IA + académico) no se guarda: se calcula. Una finalista puede tener varias auditorías (p. ej. tras una devolución).
> Devolver (CU-19) y archivar/rechazar (CU-20) **no tienen tabla propia**: son transiciones de estado registradas en `postulacion_historial` con su `motivo`.

**`adjudicacion`** (CU-05; resultado por postulación)

| Columna | Tipo | Restricciones | Nota |
|---|---|---|---|
| id | bigint | PK | |
| postulacion_id | bigint | FK, UQ, NN | |
| resultado | enum | NN | `ADJUDICADA`, `NO_ADJUDICADA` |
| puntaje_final | numeric(5,2) | CHECK (0–100), nulo | puntaje total (IA + académico) calculado al decidir (inmutable); nulo si «No adjudicar» sobre una auditoría sin puntaje académico |
| decidido_por | bigint | FK→usuario, NN | |
| fecha_adjudicacion | timestamptz | NN | entidad `BecaComedor.fecha de adjudicación` del dominio |

**`acta_adjudicacion`** (CU-08, **pendiente de consulta**): `id`, `convocatoria_id` FK, `numero` (UQ), `storage_path` (PDF en MinIO), `generada_por`, `generada_en`.
**`publicacion_resultado`** (CU-22): `id`, `codigo_publicacion_resultado` (UUID, UQ), `convocatoria_id` FK (UQ), `publicado_por` FK a `usuario`, `publicado_en` (`timestamptz`, NN) y las columnas comunes. Una fila por convocatoria; al publicar, la convocatoria pasa a `PUBLICADA` y se avisa a cada finalista con decisión (eventos `BECA_ADJUDICADA` y `BECA_NO_ADJUDICADA`). Una vez insertada, `adjudicacion` de esa convocatoria deja de ser editable (control en servicio + bitácora).

**`comunicado`** (CU-21, fusionado con avisos): `id`, `convocatoria_id` FK (nullable), `titulo`, `contenido` text, `destinatarios` (`TODOS`, `FINALISTAS`, `ADJUDICADOS`), `publicado_por`, `publicado_en`.

**`notificacion`** (CU-04, CU-07, CU-19, CU-21, CU-22; push por Firebase FCM). Eventos de aviso: cambio de estado de la postulación, `POSTULACION_DEVUELTA` (CU-19), resultado de la auditoría (CU-07), comunicados y resultados

| Columna | Tipo | Nota |
|---|---|---|
| id | bigint PK | |
| usuario_id | bigint FK, NN | destinatario |
| tipo | enum | `SUCCESS`, `INFO`, `WARNING`, `ERROR` (severidad del aviso; el motivo se deduce de `postulacion_id` / `comunicado_id`) |
| titulo, mensaje | varchar / text | |
| postulacion_id / comunicado_id | bigint FK, nullable | referencia de contexto |
| leida | boolean NN default false | consultable desde la app |
| enviada_en | timestamptz | NULL si falló el push |

**`dispositivo_fcm`**: `id`, `usuario_id` FK, `token` (`varchar(512)`, UQ parcial), `plataforma` (`varchar(20)`: `ANDROID`, `IOS`, `WEB`; los valores los valida el backend con un enum Java, la tabla no lleva `CHECK`).

---

### P5 — Becados y asistencia (CU-23, CU-09, CU-10, CU-11, CU-24)

```mermaid
erDiagram
    ADJUDICACION ||--o| BECA : "origina"
    BECA ||--o{ MOVIMIENTO_BECA : "registra"
    BECA ||--o{ ASISTENCIA : "acumula"
    CONVOCATORIA ||--o{ PLANILLA_ASISTENCIA : "genera"
    PLANILLA_ASISTENCIA ||--o{ COTEJO_ASISTENCIA : "se coteja"
    BECA { bigint id PK
           bigint adjudicacion_id FK
           varchar estado
           date fecha_inicio }
    MOVIMIENTO_BECA { bigint id PK
                      bigint beca_id FK
                      varchar tipo
                      text motivo }
    ASISTENCIA { bigint id PK
                 bigint beca_id FK
                 date fecha
                 bigint registrado_por FK }
    PLANILLA_ASISTENCIA { bigint id PK
                          bigint convocatoria_id FK
                          date fecha_desde
                          date fecha_hasta }
    COTEJO_ASISTENCIA { bigint id PK
                        bigint planilla_id FK
                        varchar resultado }
```

**`beca`** (entidad `BecaComedor` del dominio; CU-23)

| Columna | Tipo | Restricciones | Nota |
|---|---|---|---|
| id | bigint | PK | |
| adjudicacion_id | bigint | FK, NULL, UQ cuando existe | la del alta de un adjudicado (`ADJUDICADA`); **nula en la beca de un reemplazo**, que no tiene adjudicación propia (CU-23) |
| postulante_id | bigint | FK, NN | desnormalizado para consultas del becado (CU-24) |
| convocatoria_id | bigint | FK, NN | |
| estado | enum `estado_beca` | NN | `VIGENTE`, `SUSPENDIDA`, `BAJA` |
| fecha_inicio / fecha_fin | date | `CHECK fecha_fin >= fecha_inicio` | inicio: día de publicación de resultados (alta) o día del reemplazo |

Índices: `uq_beca_postulante_convocatoria` (una beca por postulante y convocatoria), `uq_beca_adjudicacion (adjudicacion_id) WHERE adjudicacion_id IS NOT NULL` y `ix_beca_convocatoria_estado`.

**`movimiento_beca`** (CU-23: baja, suspensión, reemplazo): `id`, `beca_id` FK, `tipo` (`BAJA`, `SUSPENSION`, `REACTIVACION`, `REEMPLAZO`), `motivo` text NN, `beca_reemplazante_id` FK→beca (solo en `REEMPLAZO`: la beca que ocupa el cupo liberado; `CHECK` que lo exige), `registrado_por` FK→usuario, `fecha`. Índice único parcial `uq_movimiento_beca_reemplazo (beca_id) WHERE tipo = 'REEMPLAZO'`: un cupo se reemplaza una sola vez. El **padrón vigente** es `beca WHERE estado = 'VIGENTE'`.

**`planilla_asistencia`** (CU-09): `id`, `convocatoria_id` FK, `fecha_desde`, `fecha_hasta` (`CHECK fecha_hasta >= fecha_desde`; el máximo de 31 días lo valida el servicio), `total_becados` integer NN `CHECK > 0`, `storage_path` (PDF imprimible en MinIO con espacio de firma y fotocopia de carnet), `generada_por`, `generada_en`. Se genera a partir del padrón vigente en ese momento; puede haber varias por convocatoria y no se editan.

**`asistencia`** (CU-10, CU-24)

| Columna | Tipo | Restricciones | Nota |
|---|---|---|---|
| id | bigint | PK | |
| beca_id | bigint | FK, NN | |
| fecha | date | NN | |
| hora_registro | timestamptz | NN | |
| registrado_por | bigint | FK→usuario (rol PERSONAL_COMEDOR) | |
| **UQ (beca_id, fecha)** | | | idempotencia (RNF-03) y un registro por día |

> El sistema **no** tiene biometría (CLAUDE.md §3): `asistencia` solo almacena el resultado de la verificación hecha por el comedor.

**`cotejo_asistencia`** (CU-11, extiende CU-10): `id`, `planilla_id` FK, `realizado_por` FK→usuario, `fecha_cotejo`, `total_registros`, `coincidencias`, `discrepancias`, `observaciones` text, `resultado` (`CONFORME`, `CON_DISCREPANCIAS`). `CHECK`: cantidades no negativas y `coincidencias + discrepancias = total_registros`; `CONFORME` exige 0 discrepancias y `CON_DISCREPANCIAS` al menos una con observaciones no vacías. Puede haber varios cotejos por planilla; no se editan.
No se implementó `cotejo_detalle`: el cotejo es manual y el Administrador declara las cantidades (no hay lectura de la planilla firmada).

---

### P6 — Reportes y trazabilidad (CU-12, CU-25)

**`bitacora`** (CU-25) — *append-only*

| Columna | Tipo | Nota |
|---|---|---|
| id | bigint PK | |
| usuario_id | bigint FK→usuario | NULL si la acción es del sistema/IA |
| accion | varchar(60) NN | `AUDITAR`, `DEVOLVER`, `ADJUDICAR`, `CAMBIAR_ROL`, `BAJA_BECA`, `PUBLICAR`… |
| entidad | varchar(60) | tabla afectada (nula si la acción no afecta a un registro concreto) |
| entidad_id | bigint | |
| detalle | jsonb | valores antes/después |
| ip | inet | |

Sin `UPDATE`/`DELETE` para el rol de la aplicación (`REVOKE UPDATE, DELETE ON bitacora FROM app_user`). Índices: `(usuario_id, creado_en)`, `(accion, creado_en)`.

**BI (CU-12):** sin tablas transaccionales nuevas. Se alimenta de **vistas materializadas** refrescadas en lote (RNF: BI en lote), p. ej. `mv_indicadores_convocatoria` (postulaciones recibidas, finalistas, adjudicadas, tasa de asistencia por convocatoria y mes), filtrables por gestión académica. Si el volumen lo exige, pasar a un esquema `reportes` con tablas de hechos agregadas.

---

## 4. Enumeraciones

| Enum | Valores | Observación |
|---|---|---|
| `estado_postulacion` | `borrador`*, `pendiente`, `devuelta`, `archivada`, `calificada`, `adjudicada`, `no_adjudicada` | Los seis últimos vienen del modelo de dominio. `*borrador` es adición por CU-17 (Q1). RF-06 usa otra nomenclatura (recibida, en evaluación, finalista…): **unificar** (Q2). |
| `estado_convocatoria` | `BORRADOR`, `ABIERTA`, `CERRADA`, `PUBLICADA` | `PUBLICADA` la fija el CU-22 al publicar los resultados |
| `estado_beca` | `VIGENTE`, `SUSPENDIDA`, `BAJA` | RF-19 |
| `resultado_adjudicacion` | `ADJUDICADA`, `NO_ADJUDICADA` | |
| `tipo_movimiento_beca` | `BAJA`, `SUSPENSION`, `REACTIVACION`, `REEMPLAZO` | |
| `destinatarios_comunicado` | `TODOS`, `FINALISTAS`, `ADJUDICADOS` | |
| `resultado_auditoria` | `VALIDADO`, `OBSERVADO`, `NO_VALIDO` | resultado de `auditoria_expediente` (CU-07); tipo `enum` nativo de PostgreSQL |

**Ciclo de vida de `postulacion.estado`**

```mermaid
stateDiagram-v2
    [*] --> borrador : CU-17
    borrador --> pendiente : CU-02 envía (valida CU-18)
    pendiente --> calificada : CU-03 puntaje IA
    calificada --> devuelta : CU-19
    devuelta --> pendiente : reenvío del postulante
    calificada --> archivada : CU-20
    calificada --> adjudicada : CU-05
    calificada --> no_adjudicada : CU-05 / CU-20
    adjudicada --> [*]
    no_adjudicada --> [*]
    archivada --> [*]
```

---

## 5. Índices y reglas de integridad críticas

| Objetivo | Definición |
|---|---|
| Una postulación por postulante y convocatoria | `UNIQUE (postulante_id, convocatoria_id)` en `postulacion` |
| Una convocatoria abierta por gestión | `CREATE UNIQUE INDEX ... ON convocatoria (gestion_id) WHERE estado = 'ABIERTA'` |
| Lista priorizada rápida (CU-06) | `puntaje_postulacion (puntaje_total DESC) WHERE vigente` + `postulacion (convocatoria_id, estado)` |
| Un puntaje vigente por postulación | `UNIQUE (postulacion_id) WHERE vigente` |
| Un modelo activo | `UNIQUE (activo) WHERE activo` en `modelo_preseleccion` |
| Asistencia idempotente | `UNIQUE (beca_id, fecha)` |
| Padrón vigente | `beca (convocatoria_id, estado)` |
| Búsqueda de usuarios | `usuario (ci)`, `usuario (correo)` (ya únicos) |
| Notificaciones no leídas | `notificacion (usuario_id, creado_en DESC)` (parcial, `WHERE eliminado_en IS NULL`) |
| Reglas de negocio en BD | `CHECK` de rangos (puntaje de la IA 0–70, puntaje académico 0–30, puntaje mínimo y final 0–100, fechas, cupos > 0). Las reglas con estados (p. ej. «publicar solo si todas las adjudicaciones están decididas», «motivo obligatorio al archivar») se validan en la capa de servicio con transacción. |
| Integridad referencial | claves foráneas sin `ON DELETE CASCADE` (la base las crea con la acción por defecto `NO ACTION`, que rechaza el borrado igual que `RESTRICT`); no se borran postulaciones ni usuarios (se archivan / desactivan). al eliminar un **borrador** se marca `eliminado_en` (en cascada, desde el servicio) en `documento_adjunto` y `respuesta_socioeconomica`; no hay `DELETE` físico (§1.1). |

---

## 6. Trazabilidad CU → tablas

| CU | Caso de uso | Tablas principales |
|---|---|---|
| CU-01 | Registrarse y autenticarse | `usuario`, `rol`, `postulante`, `carrera` |
| CU-02 | Enviar postulación | `postulacion`, `respuesta_socioeconomica`, `nota_academica`, `postulacion_historial` |
| CU-03 | Precalificar con IA | `puntaje_postulacion`, `modelo_preseleccion` |
| CU-04 | Consultar estado | `postulacion`, `postulacion_historial`, `notificacion` |
| CU-05 | Auditar y adjudicar becas | `adjudicacion`, `finalista`, `postulacion` |
| CU-06 | Lista priorizada | `puntaje_postulacion` + `postulacion` (consulta) |
| CU-07 | Auditar expediente finalista | `finalista`, `auditoria_expediente`, `documento_adjunto` |
| CU-08 | Acta de adjudicación | `acta_adjudicacion`, `adjudicacion` |
| CU-09 | Planilla de asistencia | `planilla_asistencia`, `beca` |
| CU-10 | Registrar asistencia digital | `asistencia`, `beca` |
| CU-11 | Cotejar contra respaldo físico | `cotejo_asistencia`, `planilla_asistencia`, `asistencia` |
| CU-12 | Dashboard BI | vistas materializadas sobre `postulacion`, `adjudicacion`, `asistencia`, `beca` |
| CU-13 | Convocatoria y gestión | `gestion_academica`, `convocatoria`, `convocatoria_documento`, `tipo_documento` |
| CU-14 | Usuarios y roles | `usuario`, `rol`, `bitacora` |
| CU-15 | Recuperar contraseña / perfil | `usuario`, `postulante` (contraseña como hash en `usuario`) |
| CU-16 | Digitalizar y adjuntar documentos | `documento_adjunto`, `tipo_documento` |
| CU-17 | Guardar borrador | `postulacion` (estado `borrador`), `respuesta_socioeconomica`, `documento_adjunto` |
| CU-18 | Validar elegibilidad y duplicados | `UNIQUE` en `postulacion`, `postulante`, `convocatoria` |
| CU-19 | Devolver para corrección | `postulacion_historial`, `postulacion`, `notificacion` |
| CU-20 | Archivar o rechazar | `postulacion_historial`, `postulacion` |
| CU-21 | Notificar finalistas / comunicados | `finalista`, `comunicado`, `notificacion`, `dispositivo_fcm` |
| CU-22 | Publicar resultados | `publicacion_resultado`, `adjudicacion`, `notificacion` |
| CU-23 | Padrón de becados | `beca`, `movimiento_beca` |
| CU-24 | Historial de asistencia y beca | `asistencia`, `beca`, `movimiento_beca` |
| CU-25 | Bitácora | `bitacora` |
| CU-26 | Parametrizar y reprocesar | `parametro_modelo`, `modelo_preseleccion`, `lote_reprocesamiento`, `puntaje_postulacion` |

Cobertura: los 26 CU tienen al menos una tabla; los CU del P4 de cierre de expediente (CU-19/20) se resuelven con `postulacion_historial`.

---

## 7. Resumen

**32 tablas** (4 son catálogos: `rol`, `carrera`, `tipo_documento`, `gestion_academica`), más 1 opcional (`cotejo_detalle`) y las vistas materializadas de BI:

| Paquete | Tablas |
|---|---|
| P1 Cuentas y acceso (5) | `rol`, `usuario`, `sesion`, `postulante`, `carrera` |
| P2 Convocatoria y postulación (9) | `gestion_academica`, `convocatoria`, `tipo_documento`, `convocatoria_documento`, `postulacion`, `respuesta_socioeconomica`, `nota_academica`, `documento_adjunto`, `postulacion_historial` |
| P3 Preselección con IA (4) | `modelo_preseleccion`, `parametro_modelo`, `puntaje_postulacion`, `lote_reprocesamiento` |
| P4 Auditoría y adjudicación (8) | `finalista`, `auditoria_expediente`, `adjudicacion`, `acta_adjudicacion`, `publicacion_resultado`, `comunicado`, `notificacion`, `dispositivo_fcm` |
| P5 Becados y asistencia (5, +1 opcional) | `beca`, `movimiento_beca`, `planilla_asistencia`, `asistencia`, `cotejo_asistencia` (+ `cotejo_detalle`) |
| P6 Reportes y trazabilidad (1) | `bitacora` (+ vistas materializadas de BI) |

---

## 8. Preguntas abiertas (consultar con la DUBSS / docente)

| # | Pregunta | Impacto en el modelo |
|---|---|---|
| Q1 | ¿El borrador (CU-17, *observado*) se modela como estado `borrador` o como tabla aparte? | Si se descarta CU-17: quitar `borrador`, el borrado lógico en cascada de borradores y `fecha_envio` nullable. |
| Q2 | Unificar estados de `Postulacion` (dominio vs. RF-06: recibida, en evaluación, finalista…). ¿«Finalista» es un estado o solo la fila en `finalista`? | Cambia el enum y las transiciones; hoy «finalista» es una tabla, no un estado. |
| Q3 | ~~¿Se recupera el puntaje 1–70 documental + 30 académico del dominio, o todo lo calcula la IA?~~ **Cerrada:** IA hasta 70 + rendimiento académico manual hasta 30 en la auditoría. | Implementado: `auditoria_expediente.puntaje_academico` (0–30), `puntaje_postulacion.puntaje_total` (0–70). |
| Q4 | Umbral mínimo de puntaje y número exacto de cupos. | `convocatoria.puntaje_minimo`, `cupos` quedan sin valor por defecto. |
| Q5 | ¿Se mantiene CU-08 (acta) y CU-11 (cotejo), pendientes de consulta? | Eliminar `acta_adjudicacion` y/o `cotejo_asistencia` / `cotejo_detalle`. |
| Q6 | Apelación/reclamo del postulante (no figura en ningún capítulo). | Tabla `apelacion` (postulacion_id, motivo, estado, resolución) si se acepta. |
| Q7 | Formatos, tamaño máximo y lista de documentos requeridos; catálogos de patrimonio y vulnerabilidad; formato de gestión y de registro universitario. | Contenido de `tipo_documento`, `CHECK` de `documento_adjunto`, catálogos. |
| Q8 | ¿Un usuario puede tener más de un rol? | Hoy 1:N (`usuario.rol_id`). Si sí: tabla `usuario_rol` N:M. |
| Q9 | Historial entre gestiones: ¿un becado se **renueva** cada gestión o postula de nuevo? | Hoy cada gestión genera una `postulacion` y una `beca` nuevas; una renovación requeriría `beca.beca_anterior_id`. |
