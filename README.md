# Cloud Computing: inscripciones con aforo limitado y cola virtual

Proyecto de prácticas de *Cloud Computing: Fundamentos e Infraestructuras* (Máster en Ingeniería Informática, UGR, curso 2026-27).

> 🚧 README provisional. Los apartados del hito 1 (dominio, NIST SP 800-145, NIST SP 500-292, arquitectura y API REST) se completarán a lo largo del hito.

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

Durante los picos, la plataforma dejará pasar a los usuarios por turnos, en grupos y en orden de llegada, para no recibir nunca más carga de la que puede atender. Cada servicio escalará por separado: se añadirán recursos solo para soportar el pico y se liberarán al terminar, de modo que solo se pague por lo que se usa. Los servicios se comunicarán mediante mensajes asíncronos, y en las llamadas directas se aplicará el patrón *Circuit Breaker*, para que el fallo de un servicio no deje sin funcionamiento a los demás.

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

## Licencia
[MIT](LICENSE)
