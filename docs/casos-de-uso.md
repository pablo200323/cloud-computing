# Casos de uso

Plataforma genérica de inscripción a actividades con aforo limitado, cola virtual y lista de espera. Ejemplo: actividades universitarias.

## Conceptos
- **Caso de uso**: descripción de una interacción completa entre un actor y el sistema para conseguir un objetivo concreto.
- **Actor**: quien interactúa con el sistema. Puede ser una persona (participante, organizador, administrador) o el propio sistema actuando por tiempo (el **reloj del sistema**).
- **Flujo principal**: el camino en el que todo sale bien. **Flujo alternativo**: una desviación (sin plazas, se acaba el tiempo, etc.).
- **Retención**: plaza apartada temporalmente a nombre de alguien mientras confirma. Caduca a los 10 minutos.
- **TTL (*time to live*)**: tiempo de vida de un dato. Al cumplirse, el dato desaparece solo. En Redis, las retenciones se guardan con TTL de 10 minutos.
- **Cola FIFO (*first in, first out*)**: el primero que llega es el primero que sale.
- **Admisión por lotes**: la cola deja pasar a N personas cada cierto intervalo, no a todas a la vez.

## Reglas de negocio
| Id | Regla |
|---|---|
| RN-1 | Una retención dura 10 minutos. Si no se confirma, la plaza vuelve a estar libre. |
| RN-2 | Una persona tiene como máximo 1 plaza (retenida o confirmada) por actividad. |
| RN-3 | La oferta desde la lista de espera da 24 h para aceptar, o 2 h si faltan menos de 24 h para la actividad. |
| RN-4 | La cola virtual y la lista de espera respetan el orden de llegada (FIFO). |
| RN-5 | La cola admite por lotes; el tamaño del lote y el intervalo son configurables. |
| RN-6 | Nunca se confirman más plazas que el aforo (no hay sobreventa). |

## Participante
| Id | Caso de uso |
|---|---|
| CU-01 | Consultar actividades |
| CU-02 | Entrar en la cola virtual |
| CU-03 | Reservar plaza (retención) |
| CU-04 | Confirmar inscripción |
| CU-05 | Apuntarse a la lista de espera |
| CU-06 | Responder a una oferta de la lista de espera |
| CU-07 | Cancelar inscripción |
| CU-08 | Consultar mis inscripciones |

**CU-01 Consultar actividades.** El participante ve el catálogo con fechas, aforo y plazas libres (aproximadas en tiempo real), y filtra por fecha o categoría.

**CU-02 Entrar en la cola virtual** (RN-4, RN-5). En la apertura de inscripciones el participante entra en la cola, ve su posición y, cuando le llega el lote, recibe un turno para reservar. *Alternativo:* si cierra la página y vuelve, conserva su posición. Si el turno no se usa, caduca.

**CU-03 Reservar plaza** (RN-1, RN-2, RN-6). Con turno, el participante pide plaza. El sistema descuenta 1 del contador atómico de plazas y crea una retención de 10 min. *Alternativos:* sin plazas → se le ofrece la lista de espera (CU-05); ya tiene plaza en esa actividad → rechazo; dos personas piden la última plaza a la vez → solo una la obtiene.

**CU-04 Confirmar inscripción** (RN-1). Dentro de los 10 min, el participante confirma. La inscripción se guarda en PostgreSQL y se le notifica. *Alternativo:* si la retención ya caducó → error y vuelta al paso de reserva.

**CU-05 Apuntarse a la lista de espera** (RN-2, RN-4). Si no hay plazas, el participante entra al final de la lista y ve su posición. *Alternativo:* ya está inscrito o en la lista → rechazo.

**CU-06 Responder a una oferta** (RN-3). Cuando se libera una plaza, el primero de la lista recibe una oferta con plazo (24 h o 2 h). Si acepta → inscripción confirmada. Si rechaza o no responde a tiempo → la oferta pasa al siguiente (CU-S2).

**CU-07 Cancelar inscripción.** El participante cancela. La plaza se libera y se dispara una oferta al primero de la lista de espera (CU-06). *Alternativo:* la actividad ya empezó → no se puede cancelar (supuesto).

**CU-08 Consultar mis inscripciones.** El participante ve sus inscripciones, sus posiciones en listas de espera y las ofertas pendientes.

## Organizador
| Id | Caso de uso |
|---|---|
| CU-09 | Crear y publicar actividad |
| CU-10 | Modificar o cancelar actividad |
| CU-11 | Consultar inscritos y lista de espera |

**CU-09 Crear y publicar actividad.** El organizador define título, descripción, fecha, aforo y la apertura y cierre de inscripciones. *Alternativo:* datos incoherentes (aforo ≤ 0, cierre posterior a la actividad) → rechazo.

**CU-10 Modificar o cancelar actividad** (RN-3, RN-6). *Ampliar aforo* → se generan ofertas a la lista de espera. *Reducir aforo* por debajo de los inscritos → rechazo (supuesto). *Cancelar* → se notifica a inscritos y a la lista de espera.

**CU-11 Consultar inscritos y lista de espera** de sus actividades, con posibilidad de exportarlos.

## Administrador
| Id | Caso de uso |
|---|---|
| CU-12 | Gestionar organizadores |
| CU-13 | Configurar parámetros |

**CU-12 Gestionar organizadores.** El administrador da o quita el rol de organizador a un usuario.

**CU-13 Configurar parámetros** (RN-1, RN-3, RN-5). El administrador ajusta el tamaño del lote, el intervalo de la cola, la duración del turno y los plazos. Por defecto: lotes de 50 personas cada 30 s, turno de 5 min, retención de 10 min y ofertas de 24 h o 2 h.

## Reloj del sistema
| Id | Caso de uso |
|---|---|
| CU-S1 | Caducar retenciones |
| CU-S2 | Caducar ofertas |
| CU-S3 | Admitir lote |
| CU-S4 | Enviar notificaciones |

**CU-S1 Caducar retenciones** (RN-1). Al cumplirse el TTL, la plaza vuelve al contador.

**CU-S2 Caducar ofertas** (RN-3). Una oferta vencida pasa al siguiente de la lista.

**CU-S3 Admitir lote** (RN-5). Cada intervalo, se dan turnos a los N primeros de la cola.

**CU-S4 Enviar notificaciones.** El worker envía los avisos de confirmación, oferta, caducidad y cancelación.

## Supuestos
- S-1: la cola virtual solo se activa en la apertura de inscripciones (o cuando la demanda supera un umbral); el resto del tiempo se reserva directamente.
- S-2: las actividades son gratuitas (no hay pago).
- S-3: la autenticación de usuarios queda fuera del alcance y se simula (por ejemplo, con un identificador de usuario en la petición).
- S-4: las notificaciones se simulan con logs o un email de prueba.
- S-5: no se puede cancelar una vez empezada la actividad, ni reducir el aforo por debajo de los inscritos.
- S-6: la duración del turno al salir de la cola es de 5 min.
- S-7: por defecto, la cola admite lotes de 50 personas cada 30 s.
- S-8: la cola está activa durante los 30 primeros minutos desde la apertura de inscripciones.
