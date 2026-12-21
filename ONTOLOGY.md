# Ontology — AI Security Portfolio

Mapa de conceptos del proyecto, con la estructura de la Ontology de Palantir Foundry
(tipos de objeto, vínculos, acciones, permisos). Es una adaptación propia para
orientarse rápido, no una integración con Foundry. Léelo antes de abrir el código;
actualízalo en el mismo cambio que mueva un concepto. Rutas relativas a esta carpeta.

## Tipos de objeto

| Objeto | Definición | Propiedades clave | Dónde vive |
|---|---|---|---|
| Principal | Identidad que entrega el servidor para el RAG; nunca el modelo | `tenant`, `user` | `rag-access-boundary/rag_boundary.py` |
| Document | Registro recuperable por el RAG | `tenant`, `document_id`, `owner_id`, `visibility` (`private`/`tenant`), `body` | tabla `documents` en `demo_boundary()` |
| Identity | Actor del gate: agente o revisor | `name`, `role` (`agent`/`reviewer`), `team` | `agent-action-gate/gate.py` |
| Case | Estado ficticio que el gate puede cambiar | clave `(team, case)`, valor `open`/`closed` | `Gate.cases` |
| ActionRequest | Propuesta guardada en el servidor | `actor`, `case`, `deadline` (+60 s), `status` | `Gate.pending[number]` |
| AuditEvent | Rastro sin contenido ni identidades | RAG: `decision`, `reason`, `count`; gate: `(number, status)` | `.audit` de cada módulo |
| DirUser / DirGroup | Identidad y grupo anidable del laboratorio, en un dominio | nombre `dominio/nombre`; miembros del grupo | `identity-policy-lab/fixtures/*.json` |
| Grant | Permiso `read` o `admin` de un principal sobre un recurso | `principal`, `resource`, `permission` | `grants` del fixture |
| Trust | Confianza direccional entre dominios | `trusting` (tiene los recursos), `trusted` (tiene las cuentas) | `trusts` del fixture |
| TraceRecord | Registro de observabilidad saneado | exactamente `event_type`, `correlation_id` (hash con sal por proceso), `stage`, `outcome`, `decision_code` | `trace-sanitizer/sanitizer.py` |

## Vínculos

- Principal → Document: puede leer si `tenant` coincide **y** (`owner_id == user` **o** `visibility == 'tenant'`).
- Identity(agent) → ActionRequest: lo propone; es el único que puede ejecutarlo.
- Identity(reviewer) → ActionRequest: lo aprueba o rechaza; mismo `team`, distinto `name`.
- ActionRequest → Case: exactamente un caso del mismo `team`, fijado al proponer.
- DirUser → DirGroup → DirGroup: pertenencia transitiva; ciclos tolerados.
- Grant → DirUser efectivo: si lo alcanza por grupos y el dominio del recurso confía en el del usuario (o es el mismo).
- AuditEvent → TraceRecord: uno a uno vía `from_rag_audit` / `from_gate_audit`; solo pasan valores de lista blanca.

## Acciones (con criterios de envío)

| Acción | Criterios; si falla alguno, se deniega sin efecto |
|---|---|
| `get_document` | Principal presente; herramienta permitida; args exactamente `{document_id}`, regex `[a-zA-Z0-9_-]{1,64}`; consulta parametrizada; inexistente = prohibido |
| `propose(close_case)` | role `agent`; herramienta en lista blanca; args exactamente `{case}`, regex `case-[0-9]{1,8}`; el caso existe en su `team` |
| `review` | role `reviewer`; mismo `team`; distinto del solicitante; `approve` es `bool` real; status `pending`; antes de `deadline` |
| `audit` (identity lab) | solo lectura; referencias desconocidas a `errors` sin conceder; informe determinista con ruta de procedencia y desviaciones `excess`/`missing` |
| `sanitize` | nunca lanza; campo desconocido se descarta; valor fuera de lista → `unknown`/`unlisted_code`; entrada inválida o excepción → `sanitizer_error` |
| `execute` | mismo actor que propuso; status `approved`; antes de `deadline`; caso todavía `open`; usa solo lo guardado y pasa a `executed`, un solo uso |

## Permisos (dos niveles, como en Foundry)

- **Sobre el esquema:** solo existen las herramientas y acciones de la lista blanca; el resto se deniega por defecto.
- **Sobre cada objeto:** filtro de tenant/team más ACL de propietario o visibilidad, aplicado en la misma consulta o transición.

## Pruebas → qué protegen

| Archivo | Protege |
|---|---|
| `rag-access-boundary/test_rag_boundary.py` (13, referencia) | ACL, tenant, entradas inválidas, identidad ausente, error del backend |
| `rag-access-boundary/test_acceptance_tenant.py` (3, nuevas) | otro tenant no recibe texto; un no propietario lee lo compartido con el tenant |
| `agent-action-gate/test_gate.py` (12, referencia) | lista blanca, revisor distinto, expiración, uso único |
| `agent-action-gate/test_acceptance_expiry.py` (4, nuevas) | aprobación vencida sin efecto; `approve` que no es `bool` no aprueba |
| `identity-policy-lab/test_identity_lab.py` (9, nuevas) | acceso directo/heredado/ausente, confianza y su dirección, ciclos, referencias desconocidas, corrección antes/después |
| `trace-sanitizer/test_sanitizer.py` (8, nuevas) | esquema y JSON final sin marcadores; error seguro; id opaco; señal allow/deny/review desde los controles reales |

## Pendiente

Agent Security Gateway todavía no existe. Su
orden está en `TASKS.md` y su especificación en `docs/BACKLOG.md`.
