# Módulo 3 — Trace Sanitizer

Especificación: `docs/BACKLOG.md` § Trace Sanitizer.

- Solo cinco campos y valores de lista blanca. Un valor nuevo (p. ej. un `decision_code`)
  se añade a su conjunto en `sanitizer.py`; nunca se copia texto libre de la entrada.
- `sanitize` no lanza excepciones: ante cualquier fallo devuelve `safe_error()`.
- Las pruebas usan marcadores ficticios (`FAKE-SECRET-7731`, `sk-test-FICTICIO-000`) y
  comprueban esquema y JSON final. Si añades un adaptador, añade su prueba de señal.
