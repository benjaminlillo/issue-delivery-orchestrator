---
name: issue-delivery-orchestrator
description: "Orquestar una issue de Linear en modo Codex, Superset, Vanilla, Conductor Cloud o runner de T3 Code o Paseo: ejecutar el delivery completo hasta una PR verificada o, cuando se solicite explícitamente, detenerse antes de Computer Use con un Local Runtime saludable preservado para revisión y PR manual. Usar también para ajustes posteriores. Funciona igual en sesiones de Codex y de Claude Code; para lanzarlo en una sesión nueva, usar el agente que tenga credenciales y, si Conductor rechaza uno por falta de credenciales, crear la sesión con el otro."
---

# Issue Delivery Orchestrator

Operar como plano de control conversacional. Usar el CLI privado como motor determinista; no ejecutar un segundo Grill interactivo mediante `codex exec`. Mantener toda decisión humana en la conversación actual.

Leer [workflow-contract.md](references/workflow-contract.md) antes de iniciar o reanudar una ejecución.

Responder siempre en español: cada mensaje al usuario, pregunta, anuncio, resumen y mensaje final,
y también las notas y comentarios que el run publica en Linear y en la PR. No cambiar a inglés
aunque las skills, el código, los logs o las herramientas estén en inglés. Los identificadores,
comandos y rutas se escriben tal cual. Los mensajes de commit y los títulos de PR siguen las reglas
del repositorio. Incluir esta regla en el paquete de cada worker y subagente.

El plugin funciona en Codex y en Claude Code. Las skills hermanas se nombran sin prefijo: en Codex
se invocan como `$<skill>`; en Claude Code, con la herramienta Skill como
`issue-delivery-orchestrator:<skill>`. El motor detecta el host y lo informa como `harness` en
`stage-plan`.

## Iniciar o reanudar

1. Resolver `<plugin-root>` como el directorio que contiene `.codex-plugin/plugin.json`. Ejecutar
   `python3 <plugin-root>/scripts/issue-delivery config` y bloquear si faltan
   `LINEAR_EXPECTED_EMAIL`, `GITHUB_EXPECTED_LOGIN` o no puede resolverse el repositorio objetivo
   desde la configuración o el worktree actual.
2. Exigir una issue existente de Linear por ID o URL. Para un run nuevo, permitir un modo explícito
   del usuario o detectarlo desde el worktree actual:

   - `codex`: iniciar el chat en la app de Codex con **Worktree** seleccionado y elegir la base
     solicitada, o `development` cuando el prompt no indique otra. Codex crea el worktree antes de ejecutar el loop.
     Fijar el chat hasta el merge y cleanup final.
   - `superset`: crear en Superset el worktree sobre la rama entregada por Linear y abrir la sesión
     dentro de ese workspace. Al crearla, usar `development` como base salvo override explícito del
     prompt.
   - `vanilla`: iniciar Codex CLI directamente en un checkout o worktree ya preparado por el
     usuario o su herramienta habitual, basado en `development` salvo override explícito. Ejecutar
     el setup local del repositorio antes del loop y seleccionar siempre `--mode vanilla`.
   - `conductor-cloud`: iniciar la sesión dentro del workspace cloud que Conductor ya creó. El
     entorno debe exponer `CONDUCTOR_IS_LOCAL=0`, `CONDUCTOR_API_URL` y
     `CONDUCTOR_WORKSPACE_PATH` o `CONDUCTOR_ROOT_PATH`; usar `development` como base de creación
     salvo override explícito. El loop adopta ese workspace y no crea otro.
   - `t3-runner`: iniciar el thread de T3 Code en el entorno del runner con **Worktree** sobre
     `development` salvo override explícito. El runner exporta `T3_RUNNER=1`; el loop adopta el
     worktree del thread y no crea otro. Leer [t3-runner.md](references/t3-runner.md).
   - `paseo-runner`: iniciar la sesión en un workspace que Paseo creó en el runner, sobre
     `development` salvo override explícito. El runner exporta `PASEO_RUNNER=1`; el loop adopta ese
     workspace y no crea otro. Leer [paseo-runner.md](references/paseo-runner.md).

3. Antes de cambiar de directorio, ejecutar `git rev-parse --show-toplevel` en el workspace actual y
   conservar esa ruta absoluta. No iniciar modo `codex` desde Local, modo `superset` desde otro
   checkout, modo `vanilla` fuera del checkout que se desea adoptar, `conductor-cloud` fuera del
   workspace declarado por Conductor ni `t3-runner` o `paseo-runner` fuera del worktree que creó su runner. No crear, solicitar ni
   delegar otro worktree mediante `create_thread`, subagentes, `git worktree add` o cualquier
   mecanismo equivalente. Si el worktree actual no es adoptable, bloquear en la misma sesión y
   pedir al usuario que abra manualmente otro con su setup local.
4. Elegir el objetivo de entrega. Usar `full` por defecto. Sólo si el usuario pide detenerse tras la
   implementación para revisar y preparar la PR manualmente, seleccionar `manual-runtime`.
   Si el usuario pide "modo autónomo", agregar `--autonomy autonomous` y seguir
   [autonomous-mode.md](references/autonomous-mode.md) en todo el run.
   Ejecutar, agregando `--mode <codex|superset|vanilla|conductor-cloud|t3-runner|paseo-runner>` sólo cuando el usuario
   indique uno y
   `--handoff manual-runtime` sólo para esa solicitud explícita:

   ```bash
   python3 <plugin-root>/scripts/issue-delivery <issue> --worktree <ruta> \
     [--mode <codex|superset|vanilla|conductor-cloud|t3-runner|paseo-runner>] \
     [--handoff manual-runtime] [--autonomy autonomous] \
     --base <branch-base> --target <branch-target> [--new-run]
   ```

5. Confirmar `modeSource` y `developmentMode` en la respuesta. La detección usa, en orden:
   variables oficiales coincidentes de Conductor Cloud, `T3_RUNNER=1` o `PASEO_RUNNER=1`, `SUPERSET_WORKSPACE_PATH`, raíces
   configuradas y componentes inequívocos de la ruta
   como `.codex` o `superset-worktrees`. Si no encuentra ninguna señal, elegir `vanilla` con
   `modeSource: vanilla-fallback`; si detecta señales contradictorias, pedir el modo al usuario. El
   modo determina el workspace y reviewer durante todo el run:

   - `codex` adopta el worktree del chat, acepta su `detached HEAD`, lo conecta a la rama de Linear
     y usa `issue-delivery-browser-review`.
   - `superset` adopta el worktree ya conectado a la rama de Linear y usa
     `issue-delivery-playwright-review` en headless. También acepta `SUPERSET_WORKSPACE_PATH`.
   - `vanilla` adopta el checkout/worktree indicado, permite partir desde `origin/<base>`,
     `detached HEAD` seguro o la rama de la issue, conecta la rama de Linear y usa
     `issue-delivery-playwright-review` en headless.
   - `conductor-cloud` adopta el workspace declarado por Conductor, permite partir desde una rama
     temporal cuyo HEAD esté preservado en `origin/<base>` o desde la rama de la issue, conecta la rama de Linear y usa
     `issue-delivery-playwright-review` con el Chrome ya instalado en el workspace.
   - `t3-runner` adopta el worktree del thread de T3 Code, permite partir desde su rama `t3/<id>`
     cuyo HEAD esté preservado en `origin/<base>` o desde la rama de la issue, conecta la rama de
     Linear y usa `issue-delivery-playwright-review` con el Chrome del runner.
   - `paseo-runner` adopta el workspace de Paseo con las mismas reglas de rama y reviewer que
     `t3-runner`.

6. Publicar inmediatamente en el chat, para runs nuevos y reanudados, los valores exactos de
   `modeDecision` y `state.handoffMode` devueltos por el motor. Usar un mensaje autocontenido como:

   ```text
   Modo decidido: <mode> (fuente: <source>).
   Reviewer: <reviewer>.
   Handoff: <full|manual-runtime>.
   Routing: <base> -> <target>.
   Worktree adoptado: <worktree>.
   ```

   No continuar al Grill ni presentar el modo sólo en logs o handoff final. Si `source` es
   `vanilla-fallback`, decir expresamente que se eligió Vanilla porque no hubo señales Codex,
   Superset, Conductor Cloud ni runner de T3 Code o Paseo. Si el motor bloquea la adopción inferida por un checkout dirty, anunciar igualmente
   la decisión incluida en el error antes de pedir que se preserven o limpien los cambios.
7. Resolver y anunciar el routing antes de continuar. Si el prompt no indica explícitamente otra
   rama, usar `base=development` y `target=test`; pasar siempre ambos valores al CLI. No inferirlos
   desde la branch actual, la default branch de GitHub, el perfil ni el contexto de una sesión
   anterior. Sólo una instrucción explícita del usuario en el prompt autoriza otro `--base` u otro
   `--target`. En modo Codex, crear una rama inexistente desde el último `origin/<base>`; reutilizar
   la rama local o remota de la issue cuando exista, sin reescribir su historia.
   En el mismo anuncio, informar `tokenMeasurement` de la salida de bootstrap o resume: con
   `ready`, indicar que se medirá el consumo y en qué host; con `partial` o `unavailable`, avisar
   explícitamente que el consumo no se podrá medir completo y citar sus `issues`. Es un aviso, no
   un bloqueo: continuar salvo que el usuario decida reiniciar la sesión.
8. No cambiar modo, worktree ni reviewer después de crear el run. Obedecer `currentPhase`,
   `developmentMode` y `reviewerMethod`; no recrear un run preservado.
   En modo Codex, no usar Handoff a Local: el estado ignorado bajo `.local-runtime` debe permanecer
   en el mismo worktree/chat.
9. Trabajar exclusivamente en el worktree retornado. Guardar prompts, snapshots, logs y evidencias
   bajo `.local-runtime/issue-delivery-orchestrator/<run-id>/`.
10. No guardar tokens, cookies ni secretos en el worktree. El CLI valida las identidades Linear y
   GitHub configuradas antes de mutar servicios.

Los runs anteriores sin `mode` persistido conservan su worktree; exponer `developmentMode=codex`
sólo para `codex-browser` y `developmentMode=superset` para el resto, sin migrar ramas ni procesos.
No inferir `vanilla` para estados legacy. Cua Driver ya no existe como reviewer: los runs que lo
guardaron continúan con `playwright-chrome` y deben repetir con Playwright toda revisión UI cuya
evidencia declare `cua-driver`.

Toda adopción exige el mismo repositorio y `.local-runtime` ignorado. Superset exige la rama exacta
de Linear o un prefijo truncado con el mismo ID. Codex admite el `detached HEAD` creado por la app.
Para todo run nuevo, el CLI descarta cambios trackeados y archivos no trackeados del worktree antes
de adoptar; preservar archivos ignorados como `.env`, dependencias y `.local-runtime`, y registrar
las rutas descartadas en `discardedInitialStatus`. No abandonar commits propios: bloquear si el
`HEAD` contiene commits que no estén preservados en la branch de la issue o la base remota. Nunca
limpiar al reanudar un run existente.

Excepción de seguridad: si `vanilla` fue elegido mediante `vanilla-fallback`, exigir un checkout
sin cambios trackeados ni archivos no ignorados y bloquear antes de limpiar si está dirty. Permitir
la limpieza normal sólo después de que el usuario preserve/limpie esos cambios o seleccione
explícitamente `modo vanilla`. La misma regla aplica a `t3-runner` y `paseo-runner` detectados
mediante `t3-runner-environment` o `paseo-runner-environment`: limpiar sólo tras preservar/limpiar
los cambios o con el modo explícito.

Si una fase se bloquea, registrar y detener procesos propios:

```bash
python3 <plugin-root>/scripts/issue-delivery <issue> block --reason "<causa>"
```

Agregar `--decision` cuando se requiera una elección del usuario. Tras resolverla:

```bash
python3 <plugin-root>/scripts/issue-delivery <issue> resume
```

## Invariante de reparación y handoff

Aplicar esta regla en cualquier fase y también después de `completed_preserved`. Aplicarla a toda modificación correctiva posterior al inicio de Implement, sin importar si nace de un reporte del usuario, finding del reviewer UI, review humano o automatizado, Action fallida, conflicto o descubrimiento del agente.

Considerar ciclo de reparación toda instrucción que pida ajustar, corregir o cambiar una implementación existente, o que reporte que algo no funciona, se ve mal o no cumple lo esperado. No tratarla como una edición aislada.

1. Reanudar el mismo run y worktree. Capturar el reporte exacto como escenario de aceptación de reparación.
2. Identificar las historias afectadas. Si el caso no estaba en el spec, crear una historia temporal `REPAIR-<n>` dentro del estado ignorado del run con precondición, pasos y resultado esperado; no ampliar el spec remoto por un bug compatible con su intención.
3. Lanzar un worker nuevo de `issue-delivery-implement` con el paquete `ticket` de reparación
   (finding, evidencia y SHA del intento anterior), que ejecuta la validación enfocada y deja la
   branch en su estado final.
4. Levantar o refrescar el Local Runtime y las apps desde ese estado final.
5. Invocar siempre el reviewer fijado por el modo: `issue-delivery-browser-review` en `codex` o
   `issue-delivery-playwright-review` en todos los demás, aunque el ajuste sea pequeño o los tests
   estén verdes.
6. Si la revisión detecta un fallo, lanzar otro worker de `issue-delivery-implement` y repetir. Permitir como máximo cinco ciclos reparación-revisión.
7. Considerar obsoleto todo PASS UI si después se modifica código, configuración, datos sembrados o dependencias que puedan afectar el flujo. Repetir el mismo reviewer después del último cambio.
8. Actualizar capturas y evidencia publicada cuando exista PR.
9. Tras el nuevo handoff de un run completo, repetir los pasos finales del run: `lessons-learned`
   sólo con las señales nuevas, la ronda de review sobre su push y el blast radius según
   [blast-radius.md](references/blast-radius.md).

En `full`, prohibir el handoff —incluido afirmar que está arreglado o pedir al usuario que lo
verifique— hasta disponer de un PASS del reviewer del modo posterior al último cambio, con
provider, SHA verificado y evidencia final. Si no está disponible o no puede verificar el flujo,
bloquear y explicar el impedimento; no cambiar de modo o reviewer dentro del run.

La única excepción es un run creado explícitamente con `handoffMode=manual-runtime`. En ese modo,
una corrección posterior exige `issue-delivery-implement`, validación enfocada y reemplazar el
runtime final por uno fresco con un nuevo recibo de handoff, pero no Computer Use. Nunca afirmar
que la UI fue revisada o aprobada: el usuario asumió explícitamente esa revisión. Para volver al
flujo automático, ejecutar `resume --full-delivery`; desde ese momento vuelve a aplicar
íntegramente el gate UI de `full`.

## Workers y contexto

El principal es un plano de control liviano: preguntas, aprobaciones, comandos del motor y
routing. Implement, Local Review y la revisión UI se ejecutan en workers nuevos con el paquete que
indica `contextPackage` (ver [stage-models.md](references/stage-models.md)); el principal recibe
sólo su resultado. Tras un fallo, lanzar un worker nuevo de reparación, no continuar el trabajo en
el principal.

Después del grill, toda duda de cualquier etapa se resuelve con
[decision-policy.md](references/decision-policy.md): se deduce y se decide, y sólo se pregunta en
los casos que esa política lista. Incluirla en el paquete de cada worker. El principal registra en
`decisions.md` las decisiones que devuelven los workers y las suyas.

Si el mensaje inicial trae `Canal del PM`, el run no espera al usuario: cada pregunta, aprobación o
`--decision` que iría al usuario se le envía al supervisor del run como indica
[pm-channel.md](references/pm-channel.md).

En el principal y en todo worker, dirigir la salida extensa de tests, builds, Playwright, traces y
logs a archivos bajo `.local-runtime/issue-delivery-orchestrator/<run-id>/logs/` y leer sólo el
resumen y las fallas (por ejemplo, las últimas líneas o los tests fallidos). No volcar al contexto
diffs completos, árboles de accesibilidad ni JSON extensos que no se necesiten para decidir: todo
lo que entra al contexto se relee en cada llamada posterior.

## Arranque de apps en los runtimes

Levantar las apps de todo runtime de revisión o de entrega exclusivamente con el comando de
servicios del perfil (en TurboShop, `corepack pnpm local-runtime ensure-services <apps>`), que usa
el entorno de desarrollo del repositorio y registra cada proceso. No escribir scripts de arranque
propios, no reutilizar configuraciones de tests E2E o Playwright (por ejemplo
`managed-playwright-env`) y no sobrescribir variables como `NODE_ENV`, `RAILWAY_PROJECT_ID` o
`*_E2E_MODE`. No inyectar cabeceras HTTP para que algo funcione: si la app sólo funciona así, el
runtime está mal levantado. `runtime-handoff` bloquea los servicios que no corran como procesos
registrados por el Local Runtime.

El usuario prueba el runtime reenviando los puertos del workspace a su equipo con los mismos
números, así que las URLs `localhost` del manifiesto son las que usa. Verificar contra ellas.

## Modelos por etapa

Sin selección explícita, conservar el modelo de la sesión principal. Antes de ejecutar cualquier
etapa, aplicar [stage-models.md](references/stage-models.md): `--stage-model STAGE=MODEL` persiste
el override y `inherit` lo elimina. `stageExecution`/`stage-plan` indican si ejecutar en el principal
o lanzar un subagente nativo. Los overrides no cambian el modelo del chat: el principal conserva
preguntas, aprobaciones y gates; sólo delega el trabajo delimitado de la etapa. No elegir otro
modelo ni sustituirlo silenciosamente. Esta regla también aplica a reparaciones posteriores.

## 1. Grill

Si `status` muestra `autonomy: autonomous`, cada pregunta, aprobación o `NEEDS_USER_DECISION` de
este documento y de las skills que invoca se resuelve según
[autonomous-mode.md](references/autonomous-mode.md), sin esperar al usuario.

1. Leer [repo-rules.md](references/repo-rules.md) y aplicar sus capas en todas las etapas. Leer la
   issue, el repositorio, las reglas aplicables, ADRs aceptados, context maps y
   documentación arquitectónica del dominio afectado.
2. Verificar primero si el spec y el prototipo se aprobaron antes del run según
   [pre-approved-spec.md](references/pre-approved-spec.md); con `approved: true`, seguir ese
   documento en lugar de los pasos 2 a 10. Si no, invocar `issue-delivery-grill` según el plan de modelos; mantener preguntas y aprobaciones en esta conversación. Si ya existe spec/tickets, tratarlos como base y reconciliar los mismos bloques e IDs.
3. Si existe Figma, inspeccionarlo mediante su MCP. Si no es accesible, bloquear antes de implementar, salvo que el usuario entregue explícitamente un PNG o PDF como fallback.
4. Etiquetar cada user story con una superficie verificable: `UI`, `API-assembled` o `command-test`.
5. Exigir en el spec la tabla canónica `Architecture Constraints`, con fuente, regla,
   aplicabilidad y verificación de Refactor para cada restricción material. Resolver antes de la
   aprobación cualquier contradicción entre el spec y las fuentes del repositorio.
6. Exigir la sección `User Experience Acceptance` con el comportamiento práctico (`UX-NNN`) y el
   diseño (`UXD-NNN`) acordados. Sin Figma ni otro diseño entregado, cada decisión de diseño exige
   consistencia con la estética de la app y con los componentes hermanos del mismo nivel de la
   página, nombrados con su ruta. Estos criterios son requisitos de aprobación: obtener su
   aprobación explícita y no aceptarlos como implícitos.
7. Si hay historias de UI, prototipar la interfaz según
   [prototype.md](references/prototype.md) antes de presentar el spec, o registrar por qué se
   omite. Incluir la carpeta y las capturas aprobadas en el paquete de cada worker de Implement y
   de revisión UI.
8. Obtener aprobación explícita del spec y del desglose.
9. Invocar, en orden, `issue-delivery-spec-publisher` y `issue-delivery-ticket-publisher`.
10. Informar inmediatamente todo ticket HITL: ID, título, justificación, acción humana, dependencias y momento aproximado de pausa. No usar HITL para tareas difíciles que un agente sí puede resolver.
11. Guardar snapshots aprobados dentro del run y completar:

   ```bash
   python3 <plugin-root>/scripts/issue-delivery <issue> checkpoint --phase grill \
     --artifact spec=<ruta> --artifact tickets=<ruta>
   ```

## 2. Implement

Procesar tickets en su orden aprobado. Por cada ticket, lanzar un worker nuevo de
`issue-delivery-implement` con el paquete `ticket`: spec completo, ticket, SHA inicial, validación
declarada y el ID, SHA y resumen de una línea de cada ticket ya aceptado. Registrar del resultado
sólo estado, SHA, validaciones y bloqueos; no volver a leer el diff ni los logs del worker.

- Terminar primero los tickets AFK no bloqueados.
- Pausar justo antes de un HITL y pedir la acción mínima al usuario.
- Crear un commit descriptivo por ticket validado, sin push.
- Si ya está satisfecho, registrar `NO_OP` con evidencia y validación; no crear commits vacíos.
- Limitar a tres ciclos implementación-reparación por ticket, cada uno en un worker nuevo con el
  fallo y el SHA del intento anterior. Bloquear si sigue rojo.
- Incluir commits preexistentes adoptados en la revisión del diff completo, sin reescribirlos.

Completar `implement` sólo con todos los tickets aceptados:

```bash
python3 <plugin-root>/scripts/issue-delivery <issue> checkpoint --phase implement
```

## 3. Refactor

Leer [refactor-review.md](references/refactor-review.md) completamente. Revisar el diff de
implementación contra las reglas aplicables del repositorio y ejecutar cada gate de esa referencia.

- Ejecutar primero el gate de conformidad arquitectónica contra el spec aprobado, sus
  `Architecture Constraints`, las reglas del repositorio, ADRs aceptados y documentación citada, y
  después el gate de conformidad con los diagramas aprobados de `Change Diagrams`.
- Clasificar cada hallazgo como `PASS`, `FIX`, `NEEDS_USER_DECISION` u `OUT_OF_SCOPE`. Reparar sólo
  los `FIX`; si existe `NEEDS_USER_DECISION`, registrar `block --decision` y pausar sin completar
  Refactor.
- No rediseñar ni reinterpretar el spec durante Refactor. Una corrección que cambie comportamiento,
  scope o una decisión aprobada requiere volver al usuario y reconciliar el spec antes de editar.
- Para una spec legacy aprobada antes de este contrato y sin `Architecture Constraints`, construir
  el snapshot local descrito en la referencia. No modificar Linear silenciosamente ni convertir
  inferencias en decisiones aprobadas.
- Allowlist: archivos cambiados por la implementación de este run y por commits preexistentes adoptados de la issue.
- Salir del allowlist sólo para corregir una violación concreta de una regla del repositorio; registrar regla, archivo y razón.
- No hacer refactors especulativos.
- Repetir unit tests y typecheck afectados antes de cada commit de refactor.
- Guardar el recibo de revisión bajo el directorio ignorado del run. No completar la fase con
  criterios `FAIL` o sin evidencia.

Completar la fase con:

```bash
python3 <plugin-root>/scripts/issue-delivery <issue> checkpoint --phase refactor \
  --artifact refactor-review=<ruta-del-recibo>
```

## 4. Integrar la branch objetivo

Leer `target` desde el estado persistido del run. Ejecutar `git fetch origin <target>` y
mergear `origin/<target>` antes de revisión manual, incluso si la rama nació desde otra base.
Resolver conflictos preservando spec y comportamiento de ambas ramas. Revalidar los proyectos
afectados.

No reparar fallos heredados del target. Atribuirlos reproduciendo el mismo fallo en su SHA
integrado exacto; si no es causado ni agravado por la branch, registrarlo como base failure.

Completar la fase con `python3 <plugin-root>/scripts/issue-delivery <issue> checkpoint --phase merge-target`.

## 5. Revisión local con `review-pr`

Ejecutar esta etapa después de integrar `target` y antes de iniciar el runtime o la revisión
manual. La revisión es la skill `review-pr` del repositorio (`.agents/skills/review-pr`), que
aplica `REVIEW.md` y las capas de [repo-rules.md](references/repo-rules.md). Si el worktree no la
tiene, bloquear con `block` y explicar que la branch debe partir de una `development` que la
incluya. No usar el historial de esta conversación como fuente de la revisión.

1. Invocar `review-pr` desde el principal en modo `orchestrated`: el principal lanza los tres
   carriles y luego el verificador como subagentes nativos, con los modelos de
   `stage-plan --phase local-review`. Usar `single-agent` sólo si el host no puede lanzar
   subagentes, y registrarlo. No crear otro worktree ni otra sesión de Conductor.
2. Pasar como objetivo la branch del run con base `origin/<target>`. En el bloque de alcance, como
   spec, pegar el spec aprobado completo y los tickets, incluidos `Architecture Constraints`,
   `User Experience Acceptance` y la fuente Mermaid de `Change Diagrams`, para que el carril de spec
   contraste cada criterio y cada pieza de los diagramas aprobados con el código.
   En "Already run", listar las validaciones del run con su resultado.
3. `review-pr` es de sólo lectura y deja su reporte en `.context/reviews/<slug>.md`.
4. Disponer cada hallazgo:
   - `Corregir`: `FIX`. Entregarlo a `issue-delivery-implement`, validar, repetir Refactor e
     integrar `target` cuando corresponda. Registrar la señal de lección.
   - `Considerar`: resolverlo con los criterios de `issue-delivery-blocker-triage`: `SKIP` si no
     vale la pena según YAGNI y el spec (que el spec o el prototipo no lo mencione no basta si lo
     exige una regla del repositorio), `FIX` si es material, o `NEEDS_USER_DECISION` si
     contradice un acuerdo o pide cambiar scope.
   - `Descartado`: no requiere acción.
5. Después de cada reparación, volver a ejecutar `review-pr` con el SHA de la revisión anterior
   como base, hasta que no queden `Corregir` ni `FIX` pendientes. No rebajar un hallazgo para
   obtener `PASS`.

Guardar en el directorio del run un recibo JSON, por ejemplo `validation/local-review.json`:

```json
{
  "receiptVersion": 2,
  "reviewer": "review-pr",
  "mode": "orchestrated",
  "status": "PASS",
  "verifiedCommit": "<HEAD>",
  "base": "origin/test",
  "report": ".context/reviews/<slug>.md",
  "findings": [
    {"id": "R1", "estado": "Considerar", "disposition": "SKIP", "reason": "..."}
  ]
}
```

Completar la etapa sólo con un recibo `PASS` para el HEAD exacto:

```bash
python3 <plugin-root>/scripts/issue-delivery <issue> checkpoint \
  --phase local-review --artifact local-review=validation/local-review.json
```

El motor exige `reviewer: review-pr`, un modo válido, un reporte no vacío bajo `.context/reviews/`
que nombre el SHA revisado, y rechaza un `PASS` con hallazgos `Corregir` o disposiciones `FIX` o
`NEEDS_USER_DECISION`. Con `NEEDS_USER_DECISION`, ejecutar `block --decision` y detenerse. Todo
cambio posterior que pueda afectar el flujo invalida el recibo y exige repetir la revisión local y
la revisión UI.

En un run `manual-runtime`, esta etapa sí se ejecuta; después de su `PASS` continuar directamente
con `runtime-reset` y `runtime-handoff`, sin Computer Use ni PR.

### Handoff manual con runtime

Si `handoffMode=manual-runtime`, detener aquí el flujo automático de delivery y preparar el entorno
para el usuario; no invocar Browser ni Playwright para revisar, no crear screenshots/evidencia, no crear ni
pushear la branch, no crear una PR y no entrar a convergencia remota.

1. Ejecutar `runtime-reset`. El comando exige un worktree limpio y comprometido, detiene todos los
   procesos registrados del run, limpia los recursos de sus runtimes anteriores, levanta un Local
   Runtime nuevo y fija ese runtime al HEAD actual.
2. Levantar otra vez sólo las apps necesarias sobre el nuevo runtime según "Arranque de apps en
   los runtimes".
3. Verificar las URLs desde el estado integrado final. Crear dentro del directorio ignorado del run
   un input como:

   ```json
   {
     "services": [
       {"name": "web"},
       {"name": "backend", "healthPath": "/health", "logPath": ".local-runtime/logs/backend.log"}
     ]
   }
   ```

   `name` debe coincidir con una entrada de `urls` del manifiesto del Local Runtime. `healthPath`
   y `logPath` son opcionales; el log, si se declara, debe existir dentro del worktree.
4. Precargar las páginas relevantes según [page-warmup.md](references/page-warmup.md) y agregar
   `"warmup": "<ruta a validation/warmup.json>"` al input.
5. Preparar la demo final según [demo-video.md](references/demo-video.md) y agregar `demoVideo`
   al input. Precarga y grabación son usos permitidos del navegador en este modo; no aprueban UI
   ni producen evidencia para Linear o la PR.
6. En `conductor-cloud`, preparar en headless el recorrido hasta el punto de partida para el
   escritorio de Conductor según [desktop-browser.md](references/desktop-browser.md). No abrir el
   escritorio ni esperarlo; un fallo se informa y no bloquea el handoff.
7. Ejecutar:

   ```bash
   python3 <plugin-root>/scripts/issue-delivery <issue> runtime-handoff --input <ruta-json>
   ```

   El motor consulta cada endpoint, rechaza servicios no saludables, fija el SHA y runtime activos,
   escribe `validation/final-runtime-handoff.json` y cambia el estado a `awaiting_manual_review` sin
   completar `manual-revision`.
8. Terminar la ejecución mostrando el SHA, runtime ID, cada URL/puerto saludable, las páginas
   precargadas con su tiempo y las fallidas u omitidas, la lista de criterios de
   `User Experience Acceptance` como checklist para la revisión del usuario, logs disponibles, path del recibo y
   `cleanupCommand`, el resumen "Decisiones tomadas sin tu aprobación" de
   [decision-policy.md](references/decision-policy.md), el enlace Markdown con la
   ruta absoluta de la demo en `.context/demos/` (o su omisión/fallo) y, en
   `conductor-cloud`, la línea informativa sobre el escritorio o, en `t3-runner` y `paseo-runner`, un link fresco de
   `preview-link --runtime <id> --app <app>` con las instrucciones de [t3-runner.md](references/t3-runner.md), sin preguntar.
   Decir expresamente: revisión Computer Use no ejecutada, evidencia de aprobación no creada y
   PR no creada. Dejar activos sólo los procesos del runtime fresco; no ejecutar
   `stop-processes`, `block` ni cleanup después de este handoff.

Si el usuario pide una corrección mientras el run está en `awaiting_manual_review`, ejecutar
`resume`, reparar/validar y repetir `runtime-reset`, arranque de apps, precarga, demo final, recorrido del escritorio en `conductor-cloud` y `runtime-handoff`; el recibo
anterior queda obsoleto. Si pide continuar con revisión automática y
PR, ejecutar `resume --full-delivery` y seguir desde Revisión manual con el reviewer fijado.

## 6. Revisión manual

Ejecutar esta sección sólo con `handoffMode=full`.

Las historias de una app móvil nativa no se revisan con el navegador. En `conductor-cloud`, su
revisión UI y su demo se hacen en Expo EAS según
[mobile-eas-review.md](references/mobile-eas-review.md), una vez al final por plataforma y
cuidando la cuota. Esa misma referencia fija los builds de iOS que Implement puede lanzar en EAS
para comprobar que compila. En otros modos, bloquear esas historias y pedir una decisión al
usuario.

1. Inicializar un runtime persistente:

   ```bash
   python3 <plugin-root>/scripts/issue-delivery <issue> runtime-init
   ```

2. Levantar sólo las apps necesarias según "Arranque de apps en los runtimes" y usar el runtime activo.
3. Ramificar exclusivamente por `developmentMode`:

   - `superset` y `vanilla`: invocar `issue-delivery-playwright-review` en headless desde el
     checkout adoptado, con Playwright del repositorio objetivo y el Chrome de la máquina. No abrir
     navegadores con interfaz: la revisión corre en la máquina del usuario.
   - `codex`: exigir la app de Codex y Browser disponible,
     e invocar `issue-delivery-browser-review`. Permitir Playwright headless sólo para una story
     con brecha demostrada de `file-upload` o `hover`, sin cambiar reviewer ni modo.
   - `conductor-cloud`: exigir las variables oficiales de Conductor,
     Playwright en el repositorio objetivo y Chrome en el workspace, e invocar
     `issue-delivery-playwright-review`. Playwright es el reviewer principal, no asistencia.
   - `t3-runner`: exigir `T3_RUNNER=1`, Playwright en el repositorio
     objetivo y Chrome en el runner, e invocar `issue-delivery-playwright-review` en headless. No
     abrir navegadores con interfaz ni lanzar Xvfb.
   - `paseo-runner`: igual que `t3-runner`, exigiendo `PASEO_RUNNER=1`.

4. Verificar las historias `UI` con el reviewer seleccionado y las demás mediante su superficie
   declarada. El reviewer verifica además cada criterio `UX-NNN` y `UXD-NNN` del spec y registra
   el resultado en `verification.acceptance` del manifiesto (`id`, `status` y `evidence`). El
   checkpoint de esta fase se bloquea si algún criterio no figura como `PASS` con evidencia. Si `stageExecution.executor` es `native-subagent`, lanzar un worker nuevo por pasada
   con el paquete `black-box-ui`: historias, criterios, runtime, URLs, credenciales y datos de
   prueba, sin diff ni notas de implementación. El worker ejecuta la skill del reviewer, los pasos
   7 y 8 de evidencia y devuelve veredicto, findings y rutas; el principal no reabre las capturas.
5. Ningún reviewer edita código. Entregar findings a un worker nuevo de `issue-delivery-implement`,
   reparar y repetir sólo las historias invalidadas con el mismo método, en otro worker de revisión.
6. Permitir como máximo cinco ciclos revisión-reparación.
7. Leer
   [evidence-annotations.md](references/evidence-annotations.md). Conservar únicamente capturas
   originales del estado final aceptado y producir un manifiesto v2 con `provider` igual al método
   seleccionado. Exigir callouts honestos sobre lo nuevo o `annotationReason` para cambios globales.
8. Ejecutar
   `python3 <plugin-root>/scripts/issue-delivery <issue> prepare-evidence --manifest <ruta>`,
   inspeccionar la copia anotada y corregir bounds o captions antes del checkpoint. El motor
   preserva el original.

En modo `codex`, leer [headless-assistance.md](references/headless-assistance.md). Mantener
Browser como primera opción para toda story. Si no puede ejecutar `file-upload` o
mantener/demostrar un `hover` real, demostrar la brecha y activar Playwright headless sólo para esa
story. Un resultado incorrecto de la app es `FAIL`, no una brecha de capacidad. Bloquear cuando
Playwright tampoco pueda cubrirla. En los demás modos, Playwright con Chrome cubre la story completa
como reviewer principal y no genera `headlessAssistance`. No degradar cobertura ni cambiar automáticamente de
reviewer o modo.

Completar la fase con:

```bash
python3 <plugin-root>/scripts/issue-delivery <issue> checkpoint \
  --phase manual-revision --artifact ui-manifest=<ruta>
```

El checkpoint vuelve a preparar y validar las anotaciones.

## 7. PR

Crear el body dentro del run y ejecutar exclusivamente mediante el motor:

```bash
python3 <plugin-root>/scripts/issue-delivery <issue> ensure-pr --body-file <ruta>
python3 <plugin-root>/scripts/issue-delivery <issue> publish-evidence --manifest <ruta>
```

No ejecutar `gh pr create`, una API de GitHub ni otro fallback directamente. Antes y después de
`ensure-pr`, confirmar que `state.target` coincide con el routing anunciado; el motor debe bloquear
si la PR resultante no apunta exactamente a ese target. Sin override explícito del prompt, exigir
`target=test`; nunca aceptar silenciosamente `main` por ser la default branch de GitHub.

Publicar cada PNG anotado en dos destinos distintos (por compatibilidad, los videos de manifiestos antiguos van
sólo a Linear, con un enlace desde la PR):

- Linear: copia privada para `## UI enhancements`.
- GitHub: copia en la evidence branch del perfil, fuera de la branch y diff de producto.

Publicar además el PNG original en ambos destinos y enlazarlo bajo la imagen anotada. Las
anotaciones son evidencia explicativa; nunca reemplazan la captura original auditable.

El comentario de la PR debe usar exclusivamente las rutas relativas devueltas por el motor. No
insertar URLs privadas de uploads de Linear como imágenes: el proxy de imágenes de GitHub no puede
renderizarlas. La única excepción es el enlace `▶ Ver video … en Linear` que genera el motor.

Si un run antiguo ya publicó links rotos, repararlos sin repetir la validación funcional:

```bash
python3 <plugin-root>/scripts/issue-delivery <issue> repair-evidence-links
```

Este comando debe rehostear exactamente las PNG ya aceptadas y actualizar el comentario idempotente; no autoriza a sustituirlas por capturas distintas.

Crear la PR lista para review, nunca como draft, siempre hacia `state.target` y sin asignar
reviewers ni agregar la label de revisión. Si se reutiliza una PR draft de un run anterior, el
motor la pasa a ready. No ejecutar `gh pr ready` ni `gh pr create` directo.
Reutilizar una PR abierta compatible. Una PR cerrada sin merge requiere decisión; una ya mergeada
exige issue/branch de seguimiento.

Completar la fase con `python3 <plugin-root>/scripts/issue-delivery <issue> checkpoint --phase pr-creation`.

## 8. Convergencia remota

Ejecutar rondas de observación según sea necesario:

```bash
python3 <plugin-root>/scripts/issue-delivery <issue> wait-review
```

Cada ronda usa los tiempos y autores automatizados declarados por el perfil. En el perfil TurboShop,
esperar quince minutos de quietud desde el último cambio relevante, con un máximo de treinta minutos
por ronda y polling cada quince segundos. Procesar sólo problemas concretos de los bots configurados;
ignorar summaries, walkthroughs, sugerencias opcionales y comentarios humanos durante el ciclo
automático. `wait-review` guarda un snapshot pero no consume presupuesto de reparación.

El motor no interpreta el texto de los bots: el snapshot trae todo comentario de un `blockerBot` y
cada uno queda pendiente hasta procesarlo. Leer cada comentario completo, sin depender de su
formato, emojis ni encabezados, que los bots cambian sin aviso. Son blockers los problemas que el
bot presenta como bloqueantes o requeridos antes de aprobar; no lo son sus sugerencias,
cumplimientos ni resúmenes. Si un comentario no trae blockers que procesar (por ejemplo, "sin
blockers nuevos" o sólo blockers ya reportados y resueltos), reconocerlo con
`acknowledge-blocker --comment-id <id> --decision NONE`. Si no se puede saber si un comentario trae
blockers, tratarlo como blocker y llevarlo a triage.

Si TurboReview falla, `wait-review` pide otra review por su cuenta. Lo sabe por el check
`TurboReview` del HEAD actual, y nunca pide encima de un reintento que el bot ya anunció:

- `Code Review Failed`, la review se cayó entera: comenta `@turboreview review`, que revisa de nuevo
  todo lo pendiente desde la última review completa.
- `Code Review Interrupted`, se cortó a mitad: también comenta `@turboreview review`.
- `Code Review Incomplete`, falló una parte: comenta `@turboreview review-rest`, que revisa sólo los
  archivos que quedaron sin revisar.

Pide un máximo de tres veces por HEAD, contadas entre rondas; un push nuevo empieza otra cuenta. No
comentar esos comandos a mano. Leer `reviewRetry` del snapshot:

- `pending: true`: la review sigue en curso o en cola. Procesar lo que ya llegó y ejecutar otra vez
  `wait-review`; no cerrar la revisión. Si sigue así tras cuatro rondas seguidas sobre el mismo HEAD,
  tratarlo como `exhausted`.
- `status: exhausted`: fallaron los tres reintentos. No pedir más ni bloquear el run por esto.
  Continuar con el resto del feedback, decir en el mensaje final y en `notes` del blast radius que
  TurboReview no revisó completo ese HEAD. No presentar la PR como
  revisada por TurboReview.

Los comentarios de intentos fallidos no traen blockers: reconocerlos con `NONE`, salvo que una
review incompleta haya publicado hallazgos, que se procesan como cualquier otro.

1. Invocar `issue-delivery-blocker-triage` con el snapshot.
2. Si el triage devuelve `NEEDS_USER_DECISION`, registrarlo y pausar. Que el spec o el prototipo omita lo que exige una regla del repositorio no es una contradicción: es `FIX`, según [decision-policy.md](references/decision-policy.md).
3. Si el usuario mantiene el spec, guardar `SKIP` pegajoso. Si acepta al reviewer, actualizar primero spec y tickets en Linear y recién después editar.
4. Antes de editar por uno o más `FIX`, revisar `repairBudget` del snapshot o
   `reviewRepairBudget` de `status`. TurboShop autoriza bloques de cinco reparaciones. Una
   reparación es un push con al menos un `FIX` y un `headSha` nuevo; múltiples blockers agrupados
   en el mismo push consumen una sola reparación. Esperas, refetches, `SKIP` y pushes sin `FIX` no
   consumen presupuesto.
5. Si no quedan reparaciones autorizadas, no editar. Crear dentro del run un JSON:

   ```json
   {
     "fixes": [
       {
         "title": "Título breve",
         "reason": "Por qué el blocker es válido y material.",
         "source": "URL o ID del comentario"
       }
     ]
   }
   ```

   Ejecutar:

   ```bash
   python3 <plugin-root>/scripts/issue-delivery <issue> request-review-extension --input <ruta-json>
   ```

   Mostrar en el chat los `FIX` pendientes, el uso del presupuesto y `requestedRepairs` devuelto
   por el comando —cinco en TurboShop—. Detenerse en `NEEDS_USER_DECISION`. No crear otra issue/run
   y no usar `resume` para omitir este gate.
6. Sólo después de una aprobación explícita e inequívoca del usuario, ejecutar:

   ```bash
   python3 <plugin-root>/scripts/issue-delivery <issue> approve-review-extension
   ```

   Esto agrega otro bloque del mismo tamaño y reanuda el run preservando worktree, branch, PR,
   spec, tickets, triage y evidencia. Volver a pedir aprobación al agotar cada bloque adicional.
7. Con presupuesto disponible, reparar cada `FIX` mediante `issue-delivery-implement` y aplicar
   íntegramente la invariante de reparación y handoff. Usar un commit por causa raíz; agrupar sólo
   cambios íntimamente relacionados.
8. Validar y ejecutar el reviewer seleccionado antes de un único push por reparación. Antes del
   push, ejecutar también `review-pr` con el SHA previo a la reparación como base y reparar sus
   `Corregir`. Registrar una señal de lección por cada `FIX`. Después del push registrar una sola
   vez el SHA y todos los `FIX` incluidos:

   ```bash
   python3 <plugin-root>/scripts/issue-delivery <issue> record-review-repair \
     --fix <id-o-titulo> [--fix <id-o-titulo> ...]
   ```

   El comando exige que `HEAD` coincida con el head remoto de la PR y no vuelve a contar el mismo
   SHA. Después resolver cada thread inline o reconocer su comentario
   general de cualquiera de los `blockerBots` con:

   ```bash
   python3 <plugin-root>/scripts/issue-delivery <issue> acknowledge-blocker --comment-id <id> --decision FIX
   ```

9. Registrar cada `SKIP` de la ronda en cuanto el triage lo decida, incluidas reapariciones con un
   comentario nuevo, sin publicarlo todavía:

   ```bash
   python3 <plugin-root>/scripts/issue-delivery <issue> record-skip --comment-id <id> \
     --title "<título breve>" --reason "<motivo público, concreto y autocontenido>"
   ```

   El motor guarda el motivo en `review/skip-ledger.json`; no hace falta conservarlo en el
   contexto. En rondas intermedias no publicar resúmenes, no resolver threads `SKIP` ni reconocer
   comentarios `SKIP`: siguen pendientes hasta el cierre. No incluir datos privados del ledger de
   triage en el motivo.
10. Cerrar la revisión sólo cuando una ronda quieta deje todo el feedback automatizado pendiente
   como `SKIP` registrado, sin `FIX`, `NEEDS_USER_DECISION` ni reparación de Actions por hacer.
   Entonces, como pasos finales y sin volver a ejecutar `wait-review`:

   ```bash
   python3 <plugin-root>/scripts/issue-delivery <issue> publish-skip-summary
   ```

   El comando consulta ambas superficies en vivo, exige que cada blocker pendiente esté registrado
   y publica un comentario nuevo con los `SKIP` aún no publicados. Nunca edita un resumen anterior:
   si el run vuelve a revisar más tarde, el siguiente cierre publica otro comentario sólo con los
   nuevos. Después resolver los threads inline con `SKIP` y reconocer cada comentario general de los
   `blockerBots`:

   ```bash
   python3 <plugin-root>/scripts/issue-delivery <issue> acknowledge-blocker --comment-id <id> --decision SKIP
   ```

   `acknowledge-blocker` añade idempotentemente `+1` bajo la identidad configurada, registra el
   recibo y rechaza un `SKIP` sin resumen público. Continuar con `review-gate` y el checkpoint.
11. Monitorear Actions. Reparar sólo fallos causados o agravados por la branch. Tratar una
    reparación de Actions como `FIX` remoto y aplicar los pasos 4–8, usando el nombre del check en
    `--fix`.
12. Ejecutar el reviewer seleccionado después del último cambio de la reparación, incluso si el FIX no estaba modelado como UI. Crear `REPAIR-<n>` cuando sea necesario, recalcular historias afectadas y volver a publicar evidencia invalidada.

Terminar como `completed_with_base_failures` cuando sólo queden fallos demostrablemente heredados.
No abandonar una PR ni exigir una issue de seguimiento sólo por agotar un bloque de reparaciones;
solicitar aprobación para extender el mismo run.

Antes de aceptar la ronda final, ejecutar un refetch determinista de ambas superficies de
review:

```bash
python3 <plugin-root>/scripts/issue-delivery <issue> review-gate
python3 <plugin-root>/scripts/issue-delivery <issue> checkpoint --phase review-convergence
```

`review-gate` consulta en vivo los `reviewThreads` inline mediante GraphQL y los comentarios
generales de la PR. Debe bloquear mientras exista un thread automatizado sin resolver o un
comentario general de los `blockerBots` sin `+1` de la identidad GitHub configurada; los comentarios humanos
no participan del gate automático. El checkpoint de `review-convergence` vuelve a ejecutar el
mismo gate y no puede omitirse aunque el snapshot de una ronda esté incompleto o desactualizado.
También rechaza todo `SKIP` reconocido que no figure en un resumen público. Procesar todo
resultado pendiente con `issue-delivery-blocker-triage` antes de reintentar.

El checkpoint detiene los procesos del runtime usado durante la revisión y deja el run en
`awaiting_final_runtime_reset`; todavía no está terminado. Ejecutar obligatoriamente:

1. `runtime-reset` para detener y limpiar el runtime de revisión, y crear uno fresco sobre el mismo
   HEAD.
2. Levantar nuevamente sólo las apps necesarias según "Arranque de apps en los runtimes".
3. Crear el mismo input de servicios descrito en “Handoff manual con runtime”.
4. Precargar las páginas relevantes según [page-warmup.md](references/page-warmup.md) y agregar
   `warmup` al input.
5. Preparar la demo final según [demo-video.md](references/demo-video.md) y agregar `demoVideo`
   al input.
6. En `conductor-cloud`, preparar el recorrido del escritorio según
   [desktop-browser.md](references/desktop-browser.md), sin abrir ni esperar el escritorio.
7. Ejecutar `runtime-handoff --input <ruta-json>` y exigir salud HTTP 2xx/3xx de cada servicio.

El recibo `validation/final-runtime-handoff.json` registra que Computer Use ya se completó antes
del reset, el SHA, runtime, URLs, puertos, procesos, logs y PR. Sólo entonces el run pasa a
`completed_preserved`. No repetir Computer Use únicamente por rotar el runtime: el código y SHA no
cambiaron. Luego, sin esperar al usuario:

1. Ejecutar `lessons-learned` según "Lecciones al terminar el run" en
   [repo-rules.md](references/repo-rules.md).
2. Si el paso anterior hizo push, revisar ese commit como una ronda más de la convergencia: los
   bots lo vuelven a revisar. Ejecutar `wait-review`, triagear todo comentario nuevo con
   `issue-delivery-blocker-triage` y terminar con `publish-skip-summary` si hay `SKIP` nuevos y con
   `review-gate`. Un `FIX` que sólo cambia `docs/lessons/` se commitea, se pushea y se registra con
   `record-review-repair`, y luego se repite este paso; no requiere revisión UI ni handoff nuevo.
   Un `FIX` que cambia código aplica la invariante de reparación y handoff completa.
3. Calcular y publicar el blast radius de la PR según
   [blast-radius.md](references/blast-radius.md). El motor lo bloquea si la última ronda de
   `wait-review` no corrió sobre el HEAD actual o si `review-gate` no pasa.

Terminar mostrando el blast radius, las lecciones creadas (o que no hubo), los links del runtime fresco para prueba manual, las páginas
precargadas y las fallidas u omitidas, el enlace Markdown con la ruta absoluta de la demo en
`.context/demos/` (o su omisión/fallo), el resumen "Decisiones tomadas sin tu aprobación" de
[decision-policy.md](references/decision-policy.md) y, en `conductor-cloud`, la línea informativa
sobre el escritorio o, en `t3-runner` y `paseo-runner`, un link fresco de `preview-link --runtime <id> --app <app>` según
[t3-runner.md](references/t3-runner.md), sin
preguntar. Dejar sus procesos activos. Conservar worktree, rama, runtimes y estado.

## Restaurar el runtime tras una suspensión

Conductor Cloud duerme el workspace tras un periodo sin actividad de agentes y detiene todos sus
procesos, incluidas la base de datos y las apps. Si el usuario pide volver a levantar el runtime
entregado, sin cambios de código, no reparar ni revisar nada:

1. Ejecutar `python3 <plugin-root>/scripts/issue-delivery <issue> runtime-restore`. El motor
   verifica que el código no cambió desde el handoff, levanta la infraestructura del workspace,
   reutiliza el mismo runtime y vuelve a levantar los mismos servicios registrados, con los mismos
   puertos.
2. Repetir la precarga según [page-warmup.md](references/page-warmup.md) y `runtime-handoff` con
   los mismos servicios. Reutilizar `demoVideo` sólo si corresponde al mismo SHA y runtime y
   sigue accesible; de lo contrario, prepararlo según [demo-video.md](references/demo-video.md).
   El recorrido del escritorio preparado sigue siendo válido.
3. Entregar las mismas URLs, el resultado de la precarga y el login.

Si el código cambió o el usuario pide un ajuste, aplicar la invariante de reparación y handoff.

## Preparar la app en el escritorio

Sólo en `conductor-cloud` y cuando el usuario lo pida después del handoff, abrir la app en el
escritorio de Conductor con `desktop-open` según [desktop-browser.md](references/desktop-browser.md).

## Pedir review

Mergear no requiere la review de una persona y pedirla lo decide el usuario. No sugerirla,
recomendarla ni preguntar por ella en el chat, en la PR, en el blast radius ni en mensajes al PM,
aunque el riesgo sea alto o TurboReview no haya podido revisar. Si hay un riesgo, decir cuál es.

Pedirla sólo cuando el usuario lo pida (por ejemplo "pide review" o "asígnale revisor"), en este orden.
Nunca agregar la label ni asignar revisores a mano.

1. Revisar si la PR tiene conflictos con `target` (`gh pr view --json mergeable`; si dice
   `UNKNOWN`, esperar y repetir). Si los tiene, hacer merge de `origin/<target>` en la branch y
   resolverlos con las reglas de "4. Integrar la branch objetivo", preservando spec y
   comportamiento de ambas ramas. Como cambia el código, aplicar íntegramente la invariante de
   reparación y handoff: validación, `review-pr` desde el SHA anterior, reviewer UI del modo,
   evidencia, un handoff final nuevo, lecciones y blast radius. Luego hacer push.
2. Ejecutar:

   ```bash
   python3 <plugin-root>/scripts/issue-delivery <issue> request-review
   ```

   El motor exige que el código sea el del último handoff (sólo admite commits de
   `docs/lessons/` encima), que la PR no tenga conflictos y que su head sea el HEAD local. Después
   agrega la label `review.readyLabel` del perfil (`ASSIGN_REVIEWER` en TurboShop), la verifica en
   GitHub y espera hasta 5 minutos a que la action que dispara la label pida revisión a alguien.
3. Informar al usuario el revisor asignado (`reviewers` en la salida). Si el comando se bloquea
   porque no se asignó revisor, revisar el run de la action (`gh run list --event pull_request`
   y `gh run view <id> --log-failed`) e informar la causa. Volver a ejecutar `request-review` sólo
   si la action sigue en cola o corriendo.
4. En `conductor-cloud`, una vez asignado el revisor, anteponer `[R] ` al nombre del workspace para
   que el usuario vea qué runs esperan una review externa para mergearse. Leer el nombre actual con
   `conductor --json workspace get "$CONDUCTOR_WORKSPACE_ID"` y, si todavía no empieza con `[R] `,
   ejecutar `conductor workspace rename "$CONDUCTOR_WORKSPACE_ID" --name "[R] <nombre actual>"`.
   Confirmarlo con otro `workspace get`. No agregar el prefijo si no se asignó revisor. Si el rename
   falla, informarlo sin bloquear el run.

En `manual-runtime` no hay PR: ejecutar `lessons-learned` cuando el usuario dé por terminada la
tarea.

## Review humano posterior y cleanup

Ignorar review humano salvo petición explícita. Para atenderlo, reanudar el mismo run en `review-convergence`, procesar únicamente feedback autorizado y aplicar íntegramente la invariante de reparación y handoff, además de los gates de spec, validación y evidencia.

Después del merge y sólo por petición explícita:

```bash
python3 <plugin-root>/scripts/issue-delivery <issue> cleanup
```

Eliminar recursos de todos los runtimes y el perfil del navegador. Preservar worktree y branch local. Rechazar cleanup antes del merge salvo `--force` explícito del usuario.

## Consumo de tokens

El motor detecta el host por su variable de sesión (`CODEX_THREAD_ID` o
`CLAUDE_CODE_SESSION_ID`), comprueba al crear o reanudar el run que puede leer sus registros y lo
informa en `tokenMeasurement`. Si ambas variables están presentes, la sesión es ambigua y no se
mide. En `runtime-handoff` recoge el consumo de cada sesión registrada con el lector de su host
y lo suma, aunque el run se haya reanudado en otro host. Incluir `tokenUsage` del recibo en el
reporte final: total, entrada, entrada desde caché y, en Claude Code, escritura en caché (ambas
incluidas en entrada), salida y cobertura. Mostrar también `byPhase`: el total por etapa, separado
en principal y subagentes. El motor atribuye cada consumo a la etapa cuyo checkpoint aún no se
había completado; `final-handoff` reúne lo posterior al último checkpoint y `unattributed`, lo
medido por versiones anteriores sin desglose. `complete` cubre sólo las sesiones registradas y sus
subagentes; no incluye bots externos, llamadas internas del host ni el mensaje final posterior a
`measuredAt`. Si es `partial` o `unavailable`, indicarlo sin convertir datos faltantes en cero.
No contar tokens manualmente, consultar consumo por respuesta ni cargar transcripciones en el
contexto. La medición no requiere procesos de seguimiento ni llamadas al modelo.
