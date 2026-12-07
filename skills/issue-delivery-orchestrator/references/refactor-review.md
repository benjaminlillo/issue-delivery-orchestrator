# Criterios obligatorios de Refactor

Aplicar esta revisión únicamente al código humano de producto creado o modificado por el run.
Obedecer primero las reglas del repositorio ([repo-rules.md](repo-rules.md)) cuando establezcan
una regla más específica. Excluir
lockfiles, migraciones generadas, snapshots y otros artefactos generados mecánicamente; registrar
cada exclusión.

## Tratamiento de tests

Excluir del scope de Refactor todos los archivos de test: unitarios e integración (`*.spec.*`,
`*.test.*`, directorios `__tests__` o equivalentes) y E2E (por ejemplo Playwright, Cypress o el
patrón definido por el repositorio). No aplicarles los gates de capas, helpers, clean code ni
tamaño, y no refactorizarlos por iniciativa propia durante esta fase.

Permitir modificar un test sólo cuando un archivo de producto refactorizado obligue a mantener sus
referencias y el comportamiento validado:

- actualizar imports o paths después de mover una unidad;
- ajustar nombres de símbolos, tipos, fixtures o mocks;
- actualizar selectores o referencias E2E que cambiaron legítimamente;
- alinear referencias de expectativas con nombres o shapes aprobados, sin cambiar el comportamiento
  esperado ni debilitar la aserción.

Limitar el cambio al ajuste necesario. No reestructurar suites, extraer helpers de test, reorganizar
casos, cambiar estilo ni ampliar o reducir cobertura como parte de Refactor. Si el test falla por un
problema ajeno al refactor, no modificarlo para ponerlo verde. Registrar cada test ajustado, el
archivo de producto que originó el cambio y la referencia concreta que debió alinearse.

## Preparar la revisión

1. Construir el scope de Refactor desde los archivos de producto del diff de implementación y los
   commits adoptados de la issue. Mantener los tests en un conjunto separado de alineación.
2. Leer el spec aprobado completo y extraer su tabla `Architecture Constraints`. Releer todos los
   las reglas del repositorio, ADRs aceptados, context maps y documentos citados por esas filas; registrar paths y
   revisiones inspeccionadas. Para una spec legacy que no tenga la tabla, crear un snapshot local
   bajo el directorio ignorado del run con esas fuentes y sólo las decisiones arquitectónicas ya
   explícitas en el spec. No actualizar Linear ni inferir decisiones nuevas; cualquier ambigüedad
   material es `NEEDS_USER_DECISION`.
3. Identificar archivos de producto creados y modificados, su cantidad de líneas actual y, para
   archivos existentes, su cantidad de líneas en el baseline anterior al run.
4. Clasificar los archivos de producto por responsabilidad: controller, service, repository,
   helper/utilidad, componente u otro.
5. Inspeccionar implementaciones y llamadas reales; no aprobar por nombre de archivo.

## Gate de conformidad arquitectónica

Ejecutar este gate antes de los gates de capas, helpers, diseño y tamaño. Comparar el diff completo
con cada `Architecture Constraint`, las reglas aplicables del repositorio y las fuentes citadas. No usar esta
fase para inventar una arquitectura mejor ni reabrir decisiones aprobadas.

Registrar cada hallazgo con una de estas decisiones:

- `PASS`: la implementación cumple la restricción y su verificación declarada.
- `FIX`: la implementación introdujo o agravó una infracción objetiva y puede corregirse dentro
  del spec, sin alterar comportamiento observable, scope ni una decisión aprobada.
- `NEEDS_USER_DECISION`: el spec contradice una fuente aplicable, dos fuentes relevantes se
  contradicen, o corregir exigiría cambiar comportamiento, scope o una decisión aprobada. No editar
  para resolverlo unilateralmente; bloquear Refactor y pedir la decisión.
- `OUT_OF_SCOPE`: la infracción es preexistente y no fue causada ni agravada por el run. Registrar
  evidencia baseline/final y no repararla.

Corregir cada `FIX`, repetir unit tests y typecheck afectados y volver a ejecutar este gate. Un
`FIX` resuelto queda registrado con su commit y resultado final `PASS`. `OUT_OF_SCOPE` no habilita
refactors vecinos. Este gate no amplía el allowlist: sólo una violación concreta de una regla del repositorio
permite modificar un archivo externo; cualquier otra reparación que lo requiera pasa a
`NEEDS_USER_DECISION`.

## Gate de conformidad con los diagramas aprobados

Ejecutar este gate después del de conformidad arquitectónica, sobre el estado final de la branch.
Leer la fuente Mermaid de cada diagrama del estado nuevo en `Change Diagrams` del spec aprobado.
Si el spec no tiene esa sección o dice `None`, registrar `PASS` con ese motivo y seguir.

- **Componentes.** Por cada nodo, ubicar su archivo y comprobar nombre exacto, tipo y contenedor.
  Comprobar que los nodos que salen ya no existen y que cada flecha corresponde a una dependencia
  real en el código. Una pieza nueva que el diagrama no muestra y que cambia la estructura aprobada
  (un módulo, servicio o controlador nuevo) también es un hallazgo.
- **Entidad relación.** Comparar entidades y migraciones del diff con tablas, columnas y relaciones
  del diagrama.
- **Arquitectura.** Comprobar que los recursos y conexiones nuevos estén declarados en el
  repositorio. Lo que vive fuera del repositorio se registra como no verificable aquí, sin bloquear.

Clasificar cada diferencia con las mismas decisiones del gate anterior: `FIX` si el código se
desvió y puede alinearse sin cambiar comportamiento ni scope; `NEEDS_USER_DECISION` si el diagrama
contradice una regla del repositorio o alinearlo cambia una decisión aprobada; `OUT_OF_SCOPE` si la
diferencia ya existía y el run no la tocó. Registrar en el recibo cada nodo con su archivo y su
resultado.

## Gate de capas

### Controllers

- Mantenerlos como adaptadores de transporte: recibir y validar la entrada, obtener contexto,
  delegar a un service y formar la respuesta.
- Rechazar reglas de negocio, decisiones de dominio, coordinación de casos de uso, acceso directo a
  repositories, formación de queries, filtrado de entidades o mutaciones de persistencia.
- Extraer toda lógica de negocio introducida hacia el service dueño.

### Services

- Mantener en el service dueño las reglas, decisiones, invariantes y coordinación del caso de uso.
- Rechazar formación de queries: query builders, joins, condiciones ORM, selects, ordenamiento,
  paginación o composición de filtros de persistencia.
- Delegar cada consulta a un método específico del repository, nombrado por la intención del caso
  de uso. Evitar pasar al repository una query formada por el service.
- No trasladar reglas de negocio al repository para eliminar lógica del service.

### Repositories

- Limitar su responsabilidad a consultas, persistencia y traducción de datos de su módulo.
- Permitir la construcción de queries necesaria para implementar sus métodos específicos.
- Rechazar reglas de negocio, decisiones de flujo, autorización de dominio, coordinación de casos
  de uso o comportamiento que dependa de la intención del usuario.

Marcar `NOT_APPLICABLE` con evidencia cuando el diff no cree ni modifique alguna de estas capas.

## Gate de helpers y reutilización

Antes de aceptar un helper nuevo:

1. Buscar por intención, nombre, firmas y operaciones equivalentes primero dentro de la app y luego
   en todo el repositorio.
2. Reutilizar una opción existente cuando su contrato y ownership sean compatibles; no duplicarla
   con otro nombre.
3. Si el mismo helper ya existe localizado en otro lugar y ambos son consumidores reales, extraer
   las dos implementaciones hacia el scope compartido más estrecho que las pueda poseer.
4. No crear una abstracción compartida para un único consumidor ni ampliar un contrato sólo para
   aparentar reutilización.

Registrar búsquedas ejecutadas, coincidencias evaluadas y decisión de reuse, extracción o
implementación local.

## Gate de diseño y clean code

Revisar y corregir únicamente problemas introducidos o agravados por el run:

- responsabilidades mezcladas o ownership duplicado;
- lógica duplicada, divergente o conocimiento repetido;
- god objects, módulos superficiales o wrappers pass-through sin conocimiento propio;
- funciones largas, anidamiento evitable, control de flujo difícil de seguir o side effects
  ocultos;
- APIs con boolean flags ambiguos, parámetros primitivos sin semántica o contratos más amplios que
  sus consumidores reales;
- acoplamiento indebido entre módulos, abstracciones con fugas o dependencias en dirección
  contraria a la arquitectura;
- estado global mutable, magic values relevantes, código muerto y generalización especulativa;
- nombres que no expresen intención o comentarios usados para compensar una estructura confusa.

No aplicar patrones de diseño por catálogo. Cada refactor debe eliminar un problema observable y
mantener interfaces pequeñas, cohesión alta y complejidad oculta por el dueño correcto.

## Gate de tamaño

Medir con `wc -l` todos los archivos humanos de producto creados o modificados. No contar tests:

- Un archivo nuevo no puede superar 200 líneas. Dividirlo por responsabilidades cohesivas antes de
  aprobarlo.
- Un archivo existente de hasta 200 líneas no puede cruzar el límite debido al run.
- Un archivo que ya superaba 200 líneas puede conservar su deuda previa, pero el run no debe
  aumentarlo materialmente. Usar como umbral operativo un crecimiento neto superior a 20 líneas o
  la incorporación de una responsabilidad nueva: cualquiera de ambos exige extraer el nuevo bloque
  hacia su dueño correcto.
- No dividir mecánicamente sólo para satisfacer el conteo. La extracción debe mejorar ownership,
  cohesión o profundidad del módulo.

Si un formato humano es indivisible por contrato y supera el límite, bloquear o registrar una
excepción sustentada en el spec o una regla del repositorio; no inventar excepciones por conveniencia.

## Recibo y cierre

Guardar un recibo Markdown bajo
`.local-runtime/issue-delivery-orchestrator/<run-id>/validation/refactor-review.md` con:

| Gate | Resultado | Evidencia | Cambios realizados |
| --- | --- | --- | --- |
| Conformidad arquitectónica | PASS | Constraints y fuentes inspeccionadas | FIX resueltos o None |
| Controllers | PASS / FIXED / NOT_APPLICABLE | Paths y símbolos | Resumen |
| Services | PASS / FIXED / NOT_APPLICABLE | Paths y símbolos | Resumen |
| Repositories | PASS / FIXED / NOT_APPLICABLE | Paths y símbolos | Resumen |
| Helpers/reuse | PASS / FIXED / NOT_APPLICABLE | Búsquedas y paths | Resumen |
| Diseño/clean code | PASS / FIXED | Findings inspeccionados | Resumen |
| Tamaño | PASS / FIXED | Conteos baseline/final | Resumen |

Incluir además:

- ledger de hallazgos arquitectónicos con ID, constraint/fuente, código afectado, decisión
  (`PASS`, `FIX`, `NEEDS_USER_DECISION`, `OUT_OF_SCOPE`), razón y resolución/commit;
- indicación de contrato canónico o snapshot legacy y, para este último, path del snapshot local;
- allowlist final;
- tests excluidos del Refactor y tests ajustados únicamente para alinear referencias;
- excepciones y exclusiones justificadas;
- archivos que salieron del allowlist para corregir una regla del repositorio;
- comandos de unit tests y typecheck ejecutados después del último refactor;
- resultado final y validaciones no ejecutadas.

No emitir el checkpoint de Refactor mientras exista un gate `FAIL`, `FIX` sin resolver,
`NEEDS_USER_DECISION`, una excepción sin fuente o una validación atribuible al refactor pendiente.

En un run autónomo, todo `NEEDS_USER_DECISION` de esta revisión se resuelve según
[autonomous-mode.md](autonomous-mode.md).
