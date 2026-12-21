# Módulo 5 — Agent Security Gateway

Especificación: `docs/BACKLOG.md` § Prioridad 1. Integra los módulos 1–3; el Identity
Policy Lab queda aparte.

- El orden es fijo: sesión → contexto autorizado → propuesta tipada → revisión humana →
  ejecución → traza saneada. Ante lo desconocido, deniega.
- El modelo nunca es autoridad: su salida es una propuesta, sin identidad ni claves extra.
- Los mensajes de `Denied` no se registran; se mapean a códigos en `DENIED_CODES`.
- `llm_model.py` es opcional: solo urllib, clave en `PORTFOLIO_*_API_KEY` (nunca
  `ANTHROPIC_API_KEY`), y las pruebas sustituyen `post`: nunca llaman a la red.
- No construyas generadores de ataques ni búsquedas de bypass: casos fijos sintéticos.
