# Módulo 2 — Agent Action Gate

**Objetivo:** una propuesta del agente no es permiso para ejecutar. La demo solo cambia un caso ficticio en memoria.

- Mantén lista explícita de acciones permitidas y denegación por defecto. El revisor debe estar autorizado y ser distinto al solicitante.
- Human-in-the-loop: la aprobación se vincula a la acción exacta y a sus argumentos tal como se registraron; no aceptes parámetros sustituidos durante la ejecución. Respeta expiración y uso único.
- Casos de aceptación: aprobación correcta produce el efecto ficticio una vez; revisión propia, revisor no autorizado, cambio de argumentos, expiración y reintento no producen efectos. Usa un reloj inyectable si hace falta para evitar esperas e intermitencias. Comprueba el estado antes y después, no solo el código de respuesta.
- Describe los límites de la versión en memoria y de un solo hilo. No presentes la demo como control de producción ni afirmes garantías de concurrencia o persistencia que no hayas implementado.

Archivos: `gate.py` (código), `test_gate.py` (12 de referencia, no tocar),
`test_acceptance_expiry.py` (nuevas).
