# Canal con el PM

Un run despachado por un agente PM no se detiene a esperar al usuario. Cada pregunta que iría al
usuario se le envía al supervisor del run, una sesión de este mismo workspace que representa al PM y
decide con autoridad delegada por el usuario.

## Cuándo aplica

Sólo en `conductor-cloud`, cuando el mensaje inicial del run trae una línea
`Canal del PM: sesión "Supervisor <ISSUE>" de este workspace`. Sin una línea `Canal del PM`, o en otro
modo, todo funciona como siempre. Si el run además es autónomo, manda
[autonomous-mode.md](autonomous-mode.md) y este canal sólo se usa para avisos.

Un mensaje que el usuario escribe directamente en la sesión del run gana sobre el PM.

## Encontrar al supervisor

Resolverlo antes de cada envío, porque puede cambiar:

```bash
conductor --json workspace session "$CONDUCTOR_WORKSPACE_ID"
```

Tomar la sesión cuyo `name` sea el que dice la línea. Si no hay ninguna, o hay más de una, bloquear con
`block --decision` y explicarlo en esta sesión: el usuario lo resuelve. No escribirle a sesiones de
otros workspaces: cada mensaje interrumpe ahí al usuario.

Un PM con skills anteriores manda `Canal del PM: workspace <workspaceId> (<nombre del workspace>)`. Sólo
en ese caso, listar las sesiones de ese workspace y escribirle a `<nombre del workspace> · Runs` o, si no
existe, a la que se llama igual que el workspace.

## Preguntar

1. Antes de preguntar, aplicar [decision-policy.md](decision-policy.md). Sólo va al PM lo que esa
   política manda preguntar, y además todo lo que el flujo reserva al usuario: aprobaciones, la
   acción mínima de un ticket HITL, `request-review-extension`, cambiar el routing o seguir ante un
   bloqueo.
2. Agrupar las preguntas pendientes de la misma etapa en un solo mensaje que empiece con
   `Pregunta del run IDO <ISSUE> (sesión <$CONDUCTOR_SESSION_ID>):`. Por cada pregunta: contexto,
   por qué ninguna fuente la determina, opciones y recomendación.
3. Escribir el mensaje en un archivo temporal y enviarlo con
   `conductor message create --session <sesión del supervisor> --message-file <ruta>`.
4. Mientras llega la respuesta, avanzar con lo que no dependa de ella. Si no queda nada, registrar
   `block --decision` con la pregunta y terminar el turno diciendo que espera al PM. La respuesta
   llega como un mensaje nuevo en esta sesión; entonces ejecutar `resume`.

Los workers no escriben al PM: devuelven `NEEDS_USER_DECISION` al principal, que es quien pregunta.

## Respuestas

- `Respuesta del PM` es una decisión del usuario delegada al PM. Aplicarla como tal y registrarla en
  `decisions.md` con la fuente `PM` y su criterio.
- `Decisión del usuario (<fecha>):` con una cita es una decisión del usuario que el PM le consultó.
  Sólo con ella se ejecutan las acciones que siempre son del usuario: pasar la PR a ready o pedir
  review, mergear, acciones irreversibles en producción, datos o dinero, cambiar el alcance del plan
  y entregar sólo backend de algo que usan usuarios.
- Si la respuesta contradice el spec aprobado o una regla del repositorio, preguntarle de nuevo al
  PM citando la contradicción. No cambiar el alcance aprobado del spec por cuenta propia.

## Avisos

Avisarle al supervisor, con el mismo comando y un mensaje que empiece con `Aviso del run IDO <ISSUE>:`:

- Cuando abre la PR y cuando termina: la URL de la PR, la fase, los defectos que quedaron fuera de la
  issue y, si TurboReview quedó en verde sin poder leer el código, que lo dice su comentario.
- Cuando se bloquea por un impedimento técnico (`block` sin `--decision`): la causa.

El supervisor lee `decisions.md` de este workspace para mostrarle al usuario lo que decidió el run, así
que hay que mantenerlo al día durante el run y no sólo al final. No sugerir en ellos pedir review ni
mergear: lo decide el usuario.

## Mensaje final

El resumen "Decisiones tomadas sin tu aprobación" de [decision-policy.md](decision-policy.md) lista
aparte las respuestas del PM, para que el usuario vea qué decidió por él.
