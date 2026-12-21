---
description: Bucle investigar → planear → ejecutar → verificar sobre TASKS.md, hasta vaciar la cola
argument-hint: "[máximo de iteraciones, por defecto 25]"
---

Arranca el bucle de trabajo de este proyecto.

1. Activa el freno del Stop hook: `python .claude/hooks/loop_gate.py --start $ARGUMENTS`
   (sin argumento usa 25 iteraciones como tope).
2. Lee `ONTOLOGY.md` y `TASKS.md`. Toma la **primera** tarea `- [ ]`.
3. Por cada tarea, en este orden:
   - **Investigar:** abre solo los archivos que señalan la ontología y la tarea; lee la
     sección citada de `docs/BACKLOG.md` si la hay.
   - **Planear:** escribe en 3–6 líneas qué archivos tocas y qué prueba demostrará que
     está hecho. Ese plan sustituye a la conversación: no repitas contexto.
   - **Ejecutar:** el cambio más pequeño que cumpla el criterio de la tarea.
   - **Verificar:** `python run_tests.py`. Para pruebas nuevas, rompe el control en una
     copia y confirma que fallan.
   - **Cerrar:** marca `- [x]`, actualiza `ONTOLOGY.md` si cambió un concepto y haz un
     commit local en español que explique el porqué. Sin push.
4. Si una tarea falla dos veces, márcala `- [!]` con la evidencia y pasa a la siguiente.
5. Sigue con la próxima tarea sin pedir permiso. Cuando el hook te deje parar, resume
   qué quedó hecho, qué quedó bloqueado y el recuento de pruebas por módulo.

Para cancelar el bucle a mano: `python .claude/hooks/loop_gate.py --stop`.
Las reglas de alcance de `CLAUDE.md` siguen vigentes dentro del bucle: nada de red,
cuentas reales, push ni despliegues.
