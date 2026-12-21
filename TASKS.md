# Cola de tareas

`/ciclo` toma la primera tarea `- [ ]`. Estados: `- [ ]` pendiente, `- [x]` hecha,
`- [!]` bloqueada tras dos intentos (con la evidencia en la misma línea). El Stop hook no
deja terminar mientras quede alguna `- [ ]` o falle `python run_tests.py`.
Cada tarea dice su criterio de hecho; la especificación completa está en `docs/BACKLOG.md`.

- [x] T1 Trace Sanitizer: módulo `trace-sanitizer/` con lista blanca de campos, código seguro ante errores y pruebas de esquema y JSON final sin marcadores de secretos. Registrar en `run_tests.py` y `ONTOLOGY.md`. (BACKLOG § Trace Sanitizer)
- [x] T2 Sección "Where this goes in a DocAgent-style RAG" en `rag-access-boundary/README.md`, sin acceder a ningún repo real.
- [x] T3 Caso de portafolio en `docs/CASE_STUDY.md` (inglés): problema, límite de confianza, diseño, prueba, qué falta para producción; mediciones separadas de hipótesis. (BACKLOG § Caso de portafolio)
- [x] T4 Identity Policy Lab: `identity-policy-lab/` con los 8 casos de aceptación. (BACKLOG § Identity Policy Lab)
- [x] T5 Agent Security Gateway: runner local que integra T1 con los módulos 1 y 2; un flujo autorizado y uno denegado sin efectos. (BACKLOG § Prioridad 1)
- [x] T6 CI: `.github/workflows/tests.yml` que corre `run_tests.py` en Python 3.11 y 3.13; `run_tests.py` con tiempo límite por módulo para que un cuelgue cuente como fallo.
- [x] T7 Búsqueda vectorial: `search_documents` en el RAG con embeddings en Python puro guardados en SQLite y el filtro tenant + ACL antes del top-k; prueba de que un casi duplicado de otro tenant no desplaza un resultado autorizado (y de que sí lo haría con el filtro después).
- [x] T8 Modo LLM real opcional: proveedor Anthropic o Gemini por `urllib`, clave solo desde variable de entorno con nombre propio del proyecto; pruebas sin red; `demo_live.py` que muestra que el modelo real solo llega a proponer.

## Hechas

- [x] Línea base reproducida (13 + 12) y pruebas de aceptación de tenant y expiración.
- [x] `ONTOLOGY.md`, estructura de carpetas y bucle con Stop hook.
