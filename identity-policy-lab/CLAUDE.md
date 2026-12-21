# Módulo 4 — Identity Policy Lab

Especificación: `docs/BACKLOG.md` § Identity Policy Lab.

- Solo lectura: el auditor propone, nunca modifica fixtures. Datos ficticios; sin AD, red
  ni técnicas ofensivas.
- Confianza direccional y denegada por defecto; `read` y `admin` independientes.
- Referencias desconocidas van a `errors` y no conceden nada.
- `fixtures/before.json` y `after.json` son la demostración: si cambias uno, la prueba
  antes/después debe seguir mostrando que la corrección conserva el acceso legítimo.
