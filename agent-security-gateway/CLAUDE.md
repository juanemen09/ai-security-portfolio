# Módulo 5 — Agent Security Gateway

Especificación: `docs/BACKLOG.md` § Prioridad 1. Integra los módulos 1–3; el Identity
Policy Lab queda aparte.

- El orden es fijo: sesión → contexto autorizado → propuesta tipada → revisión humana →
  ejecución → traza saneada. Ante lo desconocido, deniega.
- El modelo nunca es autoridad: su salida es una propuesta, sin identidad ni claves extra.
- Los mensajes de `Denied` no se registran; se mapean a códigos en `DENIED_CODES`.
- No construyas generadores de ataques ni búsquedas de bypass: casos fijos sintéticos.
