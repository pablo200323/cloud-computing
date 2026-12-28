# Especificación de la API REST

## Conceptos
- **API REST**: una forma de exponer un servicio por HTTP en la que cada cosa es un **recurso** con su URL (`/actividades/42`) y se manipula con los **verbos HTTP**.
- **Verbos**: `GET` lee sin modificar nada, `POST` crea o lanza una acción, `PATCH` modifica una parte, `PUT` sustituye entero y `DELETE` elimina o cancela.
- **Payload**: el cuerpo JSON que se envía o se recibe.
- **Código de estado**: un número que resume el resultado. `200` OK, `201` creado, `202` aceptado (se procesa después), `204` sin contenido, `401` usuario no identificado, `403` sin permiso, `404` no existe, `409` conflicto con el estado actual, `410` ya no existe (caducado), `422` datos mal formados (es el que devuelve FastAPI al validar), `423` bloqueado temporalmente y `503` servicio no disponible.
- **Parámetro de ruta / de consulta**: `/actividades/{id}` frente a `/actividades?categoria=deporte`.
- **OpenAPI**: un estándar para describir una API en un fichero. FastAPI lo genera automáticamente y ofrece una página de pruebas en `/docs`.

## Convenciones
- Prefijo de versión `/api/v1`, para poder publicar una `v2` sin romper a quien use la `v1`.
- **Identidad simulada (S-3)**: la cabecera `X-Usuario-Id: <uuid>` indica quién hace la petición. Cada servicio comprueba el rol cuando hace falta. Si falta la cabecera o no corresponde a ningún usuario, la respuesta es `401` con `USUARIO_NO_IDENTIFICADO`; si el usuario no tiene el rol necesario, `403` con `SIN_PERMISO`. Los usuarios y sus roles están en catálogo, así que reservas y notificaciones solo comprueban que la cabecera sea un UUID, no que el usuario exista ni que sea participante.
- Formato de error común:
  ```json
  { "error": { "codigo": "SIN_PLAZAS", "mensaje": "No quedan plazas libres en esta actividad" } }
  ```
- Otros códigos comunes: `422` con `DATOS_NO_VALIDOS`, cuyo mensaje indica qué campos fallan, y `503` con `BD_NO_DISPONIBLE` o `EVENTOS_NO_DISPONIBLES` si no se puede conectar con la base de datos o con RabbitMQ.
- El API Gateway usa el mismo formato en sus propios errores: `404` con `RUTA_NO_ENCONTRADA` si la ruta no corresponde a ningún servicio y `503` con `SERVICIO_NO_DISPONIBLE` si el servicio no responde.
- Fechas en ISO 8601 con zona horaria, por ejemplo `2027-02-10T18:00:00+01:00`. Las respuestas las devuelven en UTC (`2027-02-10T17:00:00Z`), que es el mismo instante. En los filtros de la URL, el `+` se escribe `%2B`.
- Todos los servicios exponen `GET /health`, que comprueba la conexión con sus dependencias (PostgreSQL y RabbitMQ, según el servicio) (el hito 5 exige un endpoint `/health` o `/healthz` que valide la conectividad con la base de datos o los servicios dependientes). Devuelve `200` con `{ "estado": "ok" }` o, si falla una dependencia, `503` con el código de error `BD_NO_DISPONIBLE` o `EVENTOS_NO_DISPONIBLES`.
- El usuario que hace la petición nunca aparece en las rutas ni en los cuerpos: se toma de `X-Usuario-Id`. El `{id}` de cada ruta es siempre el del recurso (actividad, inscripción u oferta).

## Servicio de catálogo

| Verbo | Ruta | Quién | Qué hace | CU | Respuestas |
|---|---|---|---|---|---|
| GET | `/actividades` | todos | Lista las actividades publicadas (filtros `categoria`, `desde` y `hasta`; las fechas se comparan con el inicio) | CU-01 | 200, 422 |
| GET | `/actividades/{id}` | todos | Detalle de una actividad publicada | CU-01 | 200, 404 `ACTIVIDAD_NO_ENCONTRADA` |
| POST | `/actividades` | organizador | Crea una actividad en estado `BORRADOR` | CU-09 | 201, 401, 403, 422 (datos incoherentes o inicio en el pasado) |
| GET | `/mis-actividades` | organizador | Sus actividades en cualquier estado, también los borradores | CU-09 | 200, 401, 403 |
| PATCH | `/actividades/{id}` | su organizador | Modifica datos o aforo | CU-10 | 200, 403, 409 (aforo menor que las plazas ocupadas, S-5), 503 (reservas no responde) |
| POST | `/actividades/{id}/publicar` | su organizador | Pasa de `BORRADOR` a `PUBLICADA` | CU-09 | 200, 401, 403, 404 `ACTIVIDAD_NO_ENCONTRADA`, 409 `ACTIVIDAD_NO_PUBLICABLE` (no es un borrador o ya ha empezado), 503 |
| POST | `/actividades/{id}/cancelar` | su organizador | Cancela y avisa a inscritos y a la lista de espera | CU-10 | 200, 409 |
| POST | `/sesiones` | todos | Inicio de sesión simulado (S-3): recibe el `email` y devuelve el usuario con su rol | — | 200, 401 `USUARIO_NO_IDENTIFICADO`, 422 |
| POST | `/usuarios` | todos | Alta de usuario simulada (S-3) | — | 201, 409 (email repetido) |
| GET | `/usuarios` | admin | Lista usuarios y roles | CU-12 | 200, 401, 403 |
| PATCH | `/usuarios/{id}/rol` | admin | Da o quita el rol de organizador, según el campo `rol` | CU-12 | 200, 401, 403, 404 `USUARIO_NO_ENCONTRADO`, 409 `ROL_NO_MODIFICABLE` (es administrador), 422 |

`publicar` y `cancelar` son **acciones** y no simples cambios de un campo, porque desencadenan efectos (avisos, ofertas…). Por eso se modelan como `POST` sobre una subruta.

**Ejemplo: `POST /api/v1/actividades`**
```json
{
  "titulo": "Taller de escalada",
  "descripcion": "Iniciación en rocódromo. Material incluido.",
  "categoria": "deporte",
  "lugar": "Pabellón deportivo",
  "inicio": "2027-02-10T18:00:00+01:00",
  "fin": "2027-02-10T20:00:00+01:00",
  "aforo": 30,
  "apertura_inscripcion": "2027-02-01T10:00:00+01:00",
  "cierre_inscripcion": "2027-02-09T23:59:00+01:00"
}
```
→ `201` con el mismo objeto más `id`, `estado: "BORRADOR"` y `organizador_id`.

## Servicio de reservas y cola

| Verbo | Ruta | Quién | Qué hace | CU | Respuestas |
|---|---|---|---|---|---|
| GET | `/actividades/{id}/disponibilidad` | todos | Plazas libres y si la cola está activa | CU-01 | 200, 404 `ACTIVIDAD_NO_ENCONTRADA` |
| PUT | `/actividades/{id}/bloqueo` | catálogo, en nombre de su organizador | Bloquea o desbloquea las nuevas reservas, según el campo `bloqueado`, y devuelve las plazas ocupadas. El bloqueo caduca a los 30 s | CU-10 | 200, 403, 404 |
| POST | `/actividades/{id}/cola` | participante | Entra en la cola (si ya estaba, conserva su posición) | CU-02 | 202, 409 (cola no activa) |
| GET | `/actividades/{id}/cola` | participante | Información de la cola para quien llama (`X-Usuario-Id`): su posición y, si lo tiene, su turno y cuándo vence | CU-02 | 200, 404 (no está en la cola) |
| POST | `/actividades/{id}/retenciones` | participante | Retiene una plaza durante 10 min | CU-03 | 201, 401, 403 (cola activa y sin turno), 404 `ACTIVIDAD_NO_ENCONTRADA`, 409 `SIN_PLAZAS`, `YA_TIENE_PLAZA` o `INSCRIPCION_CERRADA` (fuera del plazo de inscripción), 423 `ACTIVIDAD_BLOQUEADA` |
| POST | `/actividades/{id}/inscripciones` | participante | Confirma su retención | CU-04 | 201, 401, 404 `ACTIVIDAD_NO_ENCONTRADA`, 409 `YA_TIENE_PLAZA` (ya está inscrito), 410 `RETENCION_CADUCADA` (ha caducado o no tenía ninguna) |
| DELETE | `/inscripciones/{id}` | su participante | Cancela (la fila se queda como `CANCELADA`) y lanza una oferta al primero de la lista | CU-07 | 204, 403, 409 (actividad empezada, S-5) |
| POST | `/actividades/{id}/lista-espera` | participante | Se apunta a la lista de espera | CU-05 | 201, 409 (ya inscrito o ya en la lista) |
| POST | `/lista-espera/{id}/aceptar` | su participante | Acepta la oferta y queda inscrito | CU-06 | 201, 410 `OFERTA_CADUCADA` |
| POST | `/lista-espera/{id}/rechazar` | su participante | Rechaza la oferta, que pasa al siguiente | CU-06 | 204, 410 |
| GET | `/inscripciones` | participante | Retenciones vigentes, inscripciones, entradas en listas de espera y ofertas pendientes del usuario que hace la petición | CU-08 | 200, 401 |
| GET | `/actividades/{id}/inscripciones` | su organizador | Lista de inscritos | CU-11 | 200, 403 |
| GET | `/actividades/{id}/lista-espera` | su organizador | Lista de espera en orden | CU-11 | 200, 403 |
| GET / PUT | `/configuracion` | admin | Lee o cambia los parámetros | CU-13 | 200, 403, 422 |

**Ejemplo: `POST /api/v1/actividades/{id}/retenciones`** (sin cuerpo)
```json
{ "actividad_id": "…", "expira_en": "2027-02-01T09:10:00Z", "plazas_restantes": 7 }
```

**Ejemplo: `POST /api/v1/actividades/{id}/inscripciones`** (sin cuerpo; confirma la retención de quien llama)
```json
{ "id": "…", "actividad_id": "…", "estado": "CONFIRMADA", "origen": "DIRECTA", "confirmada_en": "2027-02-01T09:05:31Z" }
```

**Ejemplo de respuesta de `GET /api/v1/inscripciones`** (las inscripciones, por fecha de inicio de la actividad)
```json
{
  "retenciones": [
    { "actividad_id": "…", "titulo": "Vela", "inicio": "2027-02-12T09:00:00Z", "expira_en": "2027-02-01T09:10:00Z" }
  ],
  "inscripciones": [
    { "id": "…", "actividad_id": "…", "titulo": "Taller de escalada", "inicio": "2027-02-10T17:00:00Z", "estado": "CONFIRMADA", "confirmada_en": "2027-02-01T09:05:31Z" }
  ]
}
```

**Ejemplo de respuesta de `GET /api/v1/actividades/{id}/cola`**
```json
{ "posicion": 143, "tiene_turno": false, "turno_expira_en": null }
```

## Servicio de notificaciones
No atiende peticiones de usuarios, salvo una consulta para ver los avisos simulados (S-4):

| Verbo | Ruta | Quién | Qué hace | CU | Respuestas |
|---|---|---|---|---|---|
| GET | `/notificaciones` | todos | Avisos del usuario que hace la petición (confirmación, oferta, caducidad…), del más reciente al más antiguo | CU-S4 | 200, 401 |

**Ejemplo de respuesta de `GET /api/v1/notificaciones`**
```json
[
  { "id": "…", "actividad_id": "…", "tipo": "inscripcion.confirmada", "mensaje": "Tu inscripción en «Taller de escalada» está confirmada", "fecha": "2027-02-01T09:05:31Z" }
]
```

## Comunicación interna
- Catálogo → reservas: eventos `actividad.publicada`, `actividad.modificada` y `actividad.cancelada`, por RabbitMQ. Si RabbitMQ no confirma `actividad.publicada`, la actividad sigue en borrador.
- Reservas → notificaciones: eventos `inscripcion.confirmada`, `retencion.caducada`, `oferta.enviada`, `oferta.caducada`, etc., por RabbitMQ. Si RabbitMQ no responde, las inscripciones se confirman y las retenciones caducadas se liberan igualmente, pero esos avisos se pierden. Cada evento lleva un `id`, con el que notificaciones evita guardar dos veces el mismo aviso.
- Antes de reducir el aforo, catálogo pide a reservas, a través del API Gateway, que bloquee las nuevas reservas y le devuelva las plazas ocupadas. Si el cambio es válido, reservas actualiza su aforo y quita el bloqueo al recibir `actividad.modificada`.
