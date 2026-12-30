# Cloud Computing: inscripciones con aforo limitado y cola virtual

Proyecto de prácticas de *Cloud Computing: Fundamentos e Infraestructuras* (Máster en Ingeniería Informática, UGR, curso 2026-27).

## 1. Descripción del dominio

### Problema de negocio
Muchas páginas de inscripción a actividades con aforo limitado (cursos, talleres, actividades deportivas o eventos universitarios) reciben, en el momento en que abren las inscripciones, a cientos o miles de personas a la vez. Muchas incluso recargan la página una y otra vez para conseguir plaza. Ese pico dura unos minutos, y el resto del tiempo apenas hay actividad.

Una aplicación tradicional, construida como un monolito, tiene dos problemas. El primero es que no se adapta a la demanda de forma automática. Para soportar el pico hay que sobredimensionarla y replicarla entera, aunque la carga se concentre en una sola parte, y cuando la demanda baja se sigue pagando por unos recursos que solo hacían falta unos minutos. El segundo es que sus componentes dependen unos de otros: si una llamada entre ellos falla o tarda demasiado, el componente que la hizo se queda esperando y el fallo se propaga al resto del sistema.

### Solución
Para resolverlo se desarrollará una plataforma de inscripción, con las actividades universitarias como ejemplo de uso, formada por los siguientes servicios:

- **Catálogo**: gestiona las actividades y su aforo.
- **Reservas**: regula el acceso en los picos, aparta las plazas, confirma las inscripciones y gestiona la lista de espera.
- **Notificaciones**: avisa a los usuarios de lo que ocurre con sus inscripciones.

Todas las peticiones entrarán por un único punto de acceso, que las dirigirá al servicio correspondiente.

Durante los picos, la plataforma dejará pasar a los usuarios por turnos, en grupos y en orden de llegada, para no recibir nunca más carga de la que puede atender. Cada servicio escalará por separado: se añadirán recursos solo para soportar el pico y se liberarán al terminar, de modo que solo se pague por lo que se usa. Los servicios se comunicarán mediante mensajes asíncronos. Así, confirmar una inscripción no tendrá que esperar a que se generen los avisos y, en los picos, los mensajes se acumularán en una cola para que cada servicio los procese a su ritmo.

Cuando a un usuario le llegue su turno, la plataforma le guardará una plaza durante 10 minutos para que complete la inscripción. Si no la confirma en ese tiempo, la plaza vuelve a quedar libre para otra persona. Si la actividad ya está completa, podrá apuntarse a una lista de espera y, cuando se libere una plaza, se le ofrecerá automáticamente por orden de llegada.

### Casos de uso principales

#### Participante
Persona que se inscribe en las actividades.

| Id | Caso de uso |
|---|---|
| CU-01 | Consultar actividades |
| CU-02 | Entrar en la cola virtual |
| CU-03 | Reservar plaza (retención de 10 min) |
| CU-04 | Confirmar inscripción |
| CU-05 | Apuntarse a la lista de espera |
| CU-06 | Responder a una oferta de la lista de espera |
| CU-07 | Cancelar inscripción |
| CU-08 | Consultar mis inscripciones |

#### Organizador
Persona que crea y gestiona las actividades.

| Id | Caso de uso |
|---|---|
| CU-09 | Crear y publicar actividad |
| CU-10 | Modificar o cancelar actividad |
| CU-11 | Consultar inscritos y lista de espera |

#### Administrador
Persona que gestiona los organizadores y los parámetros del sistema.

| Id | Caso de uso |
|---|---|
| CU-12 | Gestionar organizadores |
| CU-13 | Configurar parámetros |

El sistema, además, caduca retenciones y ofertas, admite lotes de la cola y envía avisos de forma automática. Los flujos de cada caso de uso, las reglas de negocio y los supuestos están en [docs/casos-de-uso.md](docs/casos-de-uso.md).

## 2. Justificación según NIST SP 800-145

La aplicación aprovecha las cinco características esenciales del *cloud computing* definidas por el NIST [1] de la siguiente forma:

- **Autoservicio bajo demanda:** toda la infraestructura (servicios, bases de datos, red) se define como código y se crea, modifica o destruye de forma automática desde el flujo de despliegue, sin intervención del proveedor. Antes de abrir unas inscripciones con mucha demanda se pueden obtener más recursos en el momento.
- **Acceso amplio a la red:** los usuarios acceden desde cualquier dispositivo con conexión (móvil u ordenador) a través de una API REST sobre HTTPS. Todas las peticiones entran por un único punto de acceso, que las dirige al servicio correspondiente.
- **Asignación común de recursos:** los servicios se ejecutan en contenedores sobre recursos compartidos del proveedor, que se asignan según lo que necesite cada uno en cada momento. Además, la plataforma es genérica: muchas organizaciones y actividades comparten los mismos servicios y bases de datos.
- **Rápida elasticidad:** cada servicio escala de forma automática e independiente según su carga. Por ejemplo, al abrir unas inscripciones se añaden réplicas del servicio de reservas, que es el que recibe el pico, sin replicar el resto, y al terminar se liberan. La entrada por turnos y la cola de mensajes reparten la carga para que el escalado tenga tiempo de reaccionar.
- **Servicio medido:** cada servicio expone métricas y registros de uso, que permiten saber qué recursos consume y decidir cuándo escalar. Como los recursos se liberan cuando no hacen falta, solo se paga por lo que se usa durante los picos, y no por una capacidad fija todo el año.

## 3. Actores según NIST SP 500-292 y análisis económico

La arquitectura de referencia del NIST [2] define cinco actores: consumidor (*Cloud Consumer*), proveedor (*Cloud Provider*), intermediario (*Cloud Broker*), auditor (*Cloud Auditor*) y operador (*Cloud Carrier*). En esta aplicación se identifican así:

- **Consumidor:** las organizaciones que publican actividades y sus participantes, que usan la plataforma sin instalar ni mantener nada. A su vez, el proyecto es consumidor de la infraestructura del proveedor cloud, sobre la que despliega sus servicios.
- **Proveedor:** el proveedor de la infraestructura, que es Microsoft Azure, y el propio proyecto, que ofrece la plataforma de inscripción a las organizaciones.
- **Auditor:** un auditor externo de protección de datos que compruebe el cumplimiento del Reglamento General de Protección de Datos (RGPD), ya que la aplicación guarda datos personales de los participantes. Las comprobaciones automáticas del flujo de despliegue y los registros de la aplicación le sirven como evidencia.
- **Operador:** los operadores de red (proveedores de Internet y operadores móviles) que llevan las peticiones de los usuarios hasta la plataforma.

En este caso no se ha identificado ningún intermediario. Aparecería si, por ejemplo, un servicio central de la universidad gestionara la plataforma junto con otros servicios cloud y negociara con varios proveedores en nombre de los centros.

### Análisis económico
La demanda de la aplicación se concentra en picos de unos minutos al abrir las inscripciones, y el resto del tiempo es mínima. Con una infraestructura propia y fija habría que comprar y mantener todo el año la capacidad que exige el pico, aunque casi siempre estuviera ociosa. En la nube, en cambio, los recursos se consumen y se pagan según la demanda: en reposo se mantiene el mínimo de réplicas, durante el pico se añaden solo las de los servicios que reciben la carga, y al terminar se liberan. La inversión inicial en servidores se sustituye por un gasto variable que crece y decrece con el uso real. Además, cuando la infraestructura no se necesita, se puede destruir por completo desde el código para no generar ningún gasto.

## 4. Arquitectura

![Diagrama de arquitectura](docs/arquitectura.png)

La aplicación se divide en tres microservicios con base de datos propia. Se comunican sobre todo mediante eventos y solo se accede a ellos a través de un punto de entrada único.

### Redes
La arquitectura se divide en dos redes. En la red pública solo está el API Gateway, que es el único componente accesible desde fuera y por el que entran todas las peticiones del cliente. Los microservicios, RabbitMQ y PostgreSQL están en una red privada, sin acceso directo desde el exterior, de modo que solo pueden alcanzarlos el gateway y los propios componentes internos.

### Componentes
- **API Gateway:** recibe las peticiones del cliente y las dirige al microservicio que corresponde según la ruta.
- **Catálogo:** usuarios, roles y actividades.
- **Reservas:** cola virtual, retenciones, inscripciones y lista de espera. Tiene dos contenedores con la misma imagen:
  - **API:** atiende las peticiones y escala con varias réplicas en los picos.
  - **Reloj (1 réplica):** cada pocos segundos libera las retenciones caducadas, caduca las ofertas y admite el siguiente lote de la cola.
- **Notificaciones:** registra los avisos de cada usuario a partir de los eventos que recibe.
- **RabbitMQ:** transporta los eventos entre microservicios.
- **PostgreSQL:** un servidor con tres bases de datos separadas, una por microservicio, cada una con su propio usuario.

### Comunicación
| Conexión | Protocolo | Tipo |
|---|---|---|
| Cliente → API Gateway | HTTPS | Síncrona |
| API Gateway → microservicios | HTTP | Síncrona |
| Microservicios ↔ RabbitMQ | AMQP | Asíncrona (eventos) |
| Microservicios → PostgreSQL | SQL | Síncrona |

### Decisiones de diseño
La mayor parte de la comunicación entre microservicios se hace mediante eventos a través de RabbitMQ, siguiendo el patrón *publish-subscribe*: cada microservicio publica sus eventos sin saber quién los recibirá, y los interesados se suscriben a ellos. Se ha elegido este modelo porque una misma acción interesa a varios microservicios (al cancelar una actividad, Reservas anula las inscripciones y Notificaciones avisa a los inscritos) y porque los avisos no necesitan una respuesta inmediata: en los picos se acumulan en la cola y se procesan sin frenar las reservas. Además, si un microservicio cae, sus mensajes esperan en la cola y el resto sigue funcionando. Los datos siguen el patrón *Database per service*: cada microservicio tiene su propia base de datos dentro del mismo servidor PostgreSQL, con un usuario que solo puede acceder a ella, y los demás solo conocen esos datos a través de eventos o de su API. El reloj de reservas se ejecuta en un contenedor aparte con una sola réplica, para que escalar la API de reservas no multiplique las tareas periódicas. Por último, cuando un microservicio necesita en el momento un dato de otro, lo consulta por HTTP a través del API Gateway. Por ejemplo, antes de reducir el aforo de una actividad, Catálogo consulta a Reservas cuántas plazas hay ocupadas.

### Imagen base
Los microservicios usan `python:3.14-slim-trixie`. Ocupa unos 44 MB comprimida, frente a los 417 MB de la imagen completa, y tener menos paquetes reduce la superficie de ataque. Se ha preferido a Alpine porque usa glibc, la biblioteca de C con la que se distribuyen más paquetes de Python ya compilados.

## 5. Especificación de la API REST

Todas las rutas empiezan por `/api/v1` y usan JSON. El usuario que hace la petición se identifica con la cabecera `X-Usuario-Id`, por lo que no aparece en las rutas ni en los cuerpos; el `{id}` de cada ruta es siempre el del recurso (actividad, inscripción u oferta). Cada servicio expone además `GET /health` para comprobar su estado.

### Catálogo
- `GET /actividades`: lista las actividades publicadas. Se puede filtrar por categoría y fechas.
- `GET /actividades/{id}`: devuelve el detalle de una actividad.
- `POST /actividades`: el organizador crea una actividad.
- `PATCH /actividades/{id}`: el organizador modifica una actividad o su aforo.
- `POST /actividades/{id}/publicar`: abre la actividad al público.
- `POST /actividades/{id}/cancelar`: cancela la actividad y avisa a los inscritos.

### Reservas
- `POST /actividades/{id}/cola`: el participante entra en la cola de la actividad.
- `GET /actividades/{id}/cola`: devuelve su posición en la cola y si ya tiene turno.
- `POST /actividades/{id}/retenciones`: le guarda una plaza durante 10 minutos.
- `POST /actividades/{id}/inscripciones`: confirma la plaza guardada.
- `DELETE /inscripciones/{id}`: cancela una inscripción y ofrece la plaza al primero de la lista de espera.
- `POST /actividades/{id}/lista-espera`: el participante se apunta a la lista de espera.
- `POST /lista-espera/{id}/aceptar` y `POST /lista-espera/{id}/rechazar`: acepta o rechaza la plaza que se le ofrece.
- `GET /inscripciones`: devuelve las inscripciones y listas de espera del usuario que hace la petición.

### Notificaciones
- `GET /notificaciones`: devuelve los avisos del usuario que hace la petición.

### Ejemplos de payloads

Crear una actividad (`POST /api/v1/actividades`):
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

Consultar la posición en la cola (`GET /api/v1/actividades/{id}/cola`), respuesta:
```json
{ "posicion": 143, "tiene_turno": false, "turno_expira_en": null }
```

Guardar una plaza (`POST /api/v1/actividades/{id}/retenciones`), respuesta `201`:
```json
{ "actividad_id": "…", "expira_en": "2027-02-01T09:10:00Z", "plazas_restantes": 7 }
```

Error común a todos los servicios:
```json
{ "error": { "codigo": "SIN_PLAZAS", "mensaje": "No quedan plazas libres en esta actividad" } }
```

La especificación completa, con todas las rutas y sus códigos de respuesta, está en [docs/api.md](docs/api.md).

## 6. Infraestructura como código

La infraestructura se define con Terraform en [infra/](infra/) y se crea en Azure, en la región de España (`spaincentral`).

| Módulo | Recursos |
|---|---|
| [network](infra/modules/network/) | Red virtual, subred pública y privada, una tabla de rutas y un grupo de seguridad por subred |
| [compute](infra/modules/compute/) | Máquina virtual Ubuntu con Docker, tarjeta de red e IP pública |
| [storage](infra/modules/storage/) | Disco de datos independiente de la máquina |

### Seguridad
- **Subred pública:** admite el puerto 80 desde Internet y el 22 (SSH) solo desde la IP de quien administra. El acceso por SSH es con clave, sin contraseña.
- **Subred privada:** solo admite el puerto 5432 desde la subred pública. Está preparada para una base de datos gestionada y ahora no contiene ningún recurso.

### Persistencia
Los datos se guardan en un disco de 32 GB separado del sistema y montado en `/data`, de modo que se conservan aunque se sustituya la máquina. La primera opción fue PostgreSQL gestionado, pero Azure lo rechazó por falta de capacidad (`RegionalAllocationFailed`) en España y Bélgica, y en Austria el tamaño elegido no estaba disponible.

### Estado remoto y secretos
El estado se guarda en Azure Blob Storage, con bloqueo para impedir dos ejecuciones simultáneas y con versiones para recuperar uno anterior. Este almacén se crea aparte, por lo que `terraform destroy` no lo elimina. El acceso usa la sesión de Azure CLI, sin claves en el código.

Los valores propios de cada despliegue se declaran en `variables.tf` y se escriben en `terraform.tfvars`, excluido de Git. [terraform.tfvars.example](infra/terraform.tfvars.example) sirve de plantilla.

### Despliegue
Requiere Terraform 1.17, Azure CLI y permiso sobre el almacén del estado.

```bash
az login
cd infra
cp terraform.tfvars.example terraform.tfvars   # y completar los valores
terraform init
terraform plan
terraform apply
```

## 7. Experimento del *Reconciler Pattern*

Se modifica a mano una regla del grupo de seguridad para comprobar que Terraform detecta la diferencia con el código y la corrige. En las salidas se han ocultado la IP y la suscripción.

### 1. Estado deseado
El código solo permite SSH desde la IP de quien administra.

```text
$ terraform apply
Plan: 17 to add, 0 to change, 0 to destroy.
Apply complete! Resources: 17 added, 0 changed, 0 destroyed.
```

![Regla SSH limitada a una IP](docs/hito3/1-estado-deseado.png)

Esta salida corresponde a una creación completa desde cero, repetida después del experimento con la versión final del código.

### 2. Inducción de *drift*
En el portal de Azure se cambia el origen de `allow-ssh-admin` a `Any`, lo que abre SSH a todo Internet.

![Regla SSH abierta desde el portal](docs/hito3/2-drift.png)

### 3. Observación
`terraform plan` compara el código con la infraestructura real y encuentra la discrepancia. Extracto de la salida:

```diff
$ terraform plan
  # module.network.azurerm_network_security_group.public will be updated in-place
      name                  = "allow-ssh-admin"
-     source_address_prefix = "*"
+     source_address_prefix = "<mi-ip>/32"

Plan: 0 to add, 1 to change, 0 to destroy.
```

### 4. Reconciliación
`terraform apply` devuelve la regla a su valor declarado, y un nuevo `plan` ya no encuentra diferencias.

```text
$ terraform apply
module.network.azurerm_network_security_group.public: Modifications complete after 4s
Apply complete! Resources: 0 added, 1 changed, 0 destroyed.

$ terraform plan
No changes. Your infrastructure matches the configuration.
```

![Regla SSH corregida](docs/hito3/3-reconciliado.png)

### Verificación de apagado
Al terminar se destruye todo para no generar gasto.

```text
$ terraform destroy
Plan: 0 to add, 0 to change, 17 to destroy.
Destroy complete! Resources: 17 destroyed.

$ az group exists -n rg-cc-inscripciones
false
```

## 8. Estado actual

El sistema se levanta en local con Docker Compose. Los tres microservicios ya permiten crear, publicar y consultar actividades, reservar una plaza, confirmarla, consultar las inscripciones y los avisos, y dar o quitar el rol de organizador.

Todo ello se puede usar desde una interfaz web sencilla, servida por el API Gateway. Se accede con el email de un usuario existente, y cada rol ve sus propias acciones: el participante reserva y confirma plazas, el organizador crea y publica actividades, y el administrador gestiona los organizadores.

La cola virtual, la lista de espera, la cancelación de inscripciones y el resto de casos de uso están diseñados, pero todavía no implementados.

La infraestructura en Azure se crea y se destruye con Terraform, pero la aplicación todavía no se despliega en ella: por ahora se ejecuta en local.

## Flujo de trabajo

### Estrategia de ramas
- `main`: versión estable. Está protegida: no se sube nada directamente, todo entra mediante Pull Request.
- Ramas de trabajo creadas desde `main`, una por historia de usuario o tarea:
  - `feat/<descripción>`: nueva funcionalidad.
  - `fix/<descripción>`: corrección de errores.
  - `docs/<descripción>`: documentación.
  - `refactor/<descripción>`: reorganización sin cambiar comportamiento.
- Cada rama se integra en `main` con un Pull Request revisado y se borra tras la fusión.

### Convención de commits
Se sigue la convención Conventional Commits: `tipo: descripción`.

| Tipo | Uso | Ejemplo |
|---|---|---|
| `feat` | Nueva funcionalidad | `feat: añade retención de plaza con caducidad` |
| `fix` | Corrección de un error | `fix: evita inscripción duplicada con doble clic` |
| `docs` | Documentación | `docs: completa la sección NIST del README` |
| `refactor` | Reorganización sin cambio de comportamiento | `refactor: separa la lógica de la cola en un módulo` |
| `test` | Pruebas | `test: cubre la expiración de reservas` |
| `chore` | Mantenimiento | `chore: actualiza dependencias` |

## Referencias
1. P. Mell y T. Grance, *The NIST Definition of Cloud Computing*, NIST Special Publication 800-145, National Institute of Standards and Technology, septiembre de 2011. https://nvlpubs.nist.gov/nistpubs/Legacy/SP/nistspecialpublication800-145.pdf
2. F. Liu, J. Tong, J. Mao, R. Bohn, J. Messina, L. Badger y D. Leaf, *NIST Cloud Computing Reference Architecture*, NIST Special Publication 500-292, National Institute of Standards and Technology, septiembre de 2011. https://nvlpubs.nist.gov/nistpubs/Legacy/SP/nistspecialpublication500-292.pdf

## Licencia
[MIT](LICENSE)
