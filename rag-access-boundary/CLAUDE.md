# Módulo 1 — RAG Access Boundary

**Objetivo:** solo los registros autorizados pueden llegar al contexto del modelo simulado.

- Conserva identidad obtenida del servidor, aislamiento por tenant y ACL de documento. El cliente o el modelo no pueden elegir la identidad ni modificar los filtros de acceso.
- Mantén autorización antes de seleccionar el conjunto que puede alimentar el contexto. Si hay ranking, verifica que un registro de otro tenant no desplace un resultado autorizado dentro del top-k.
- Conserva consultas parametrizadas y el acceso de solo lectura. No devuelvas texto ni metadatos de documentos excluidos al generador o en la respuesta.
- Casos de aceptación con fixtures sintéticos: documento accesible; tenant distinto; mismo tenant sin permiso; identidad ausente; búsqueda sin resultados autorizados. Aserta el contenido exacto que llega al generador simulado, no solo el texto de salida.
- Documenta dónde iría el control en un RAG tipo DocAgent. No hace falta acceder al repositorio real ni usar un LLM para demostrar el control.

Archivos: `rag_boundary.py` (código), `test_rag_boundary.py` (13 de referencia, no tocar),
`test_acceptance_tenant.py` y `test_acceptance_vector.py` (nuevas).
