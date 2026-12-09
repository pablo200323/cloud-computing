# Cloud Computing: inscripciones con aforo limitado y cola virtual

Proyecto de prácticas de *Cloud Computing: Fundamentos e Infraestructuras* (Máster en Ingeniería Informática, UGR, curso 2026-27).

> 🚧 README provisional. Los apartados del hito 1 (dominio, NIST SP 800-145, NIST SP 500-292, arquitectura y API REST) se completarán a lo largo del hito.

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
