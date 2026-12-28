# Política de decisiones

Un run pierde su propósito si se detiene por preguntas que el grill pudo resolver o que el agente
puede deducir. Esta política aplica a todas las etapas posteriores al grill: Implement, Refactor,
`review-pr`, revisión UI, triage de blockers y reparaciones. Los workers la reciben en su paquete.

## Antes de preguntar, deducir

Ante una duda, buscar la respuesta en este orden y decidir con la primera fuente que la determine:

1. El spec aprobado, incluida su tabla `Pre-resolved questions`, los tickets y las decisiones del
   grill, salvo en lo que choque con una regla del repositorio.
2. Lo que la issue pide de forma literal, con el menor alcance posible (YAGNI). Lo no
   imprescindible va a `Deferred`.
3. Las reglas del repositorio ([repo-rules.md](repo-rules.md)) y los patrones existentes de la app.
   Una regla del repositorio gana sobre el spec, salvo una excepción que el usuario decidió y quedó
   registrada.
4. Lo más consistente para el usuario final: que el cambio se comporte como los flujos parecidos
   que ya usa en la app. Mismos pasos, textos, estados vacíos, mensajes de error, confirmaciones,
   ubicación de acciones y navegación. Si dos opciones cumplen la issue, elegir la que el usuario
   ya conoce de otra pantalla y nombrarla en el fundamento.
5. El comportamiento actual en todo lo que la issue no pide cambiar.
6. Sin Figma u otro diseño, la estética de la app y los componentes hermanos de la página.

## Cuando el spec y una regla no coinciden

`REVIEW.md` cuenta aquí como regla del repositorio, igual que las capas de
[repo-rules.md](repo-rules.md). Aplica al implementar y al evaluar un hallazgo de `review-pr` o de un
bot:

- **El spec, el ticket o el prototipo aprobado no dice nada sobre lo que exige la regla.** Omitir no es
  contradecir: cumplir la regla. Un hallazgo válido de este tipo es `FIX`, nunca `SKIP` porque el
  prototipo no lo muestra. Registrar la diferencia en `decisions.md` y en la descripción de la PR.
- **Lo aprobado contradice la regla de forma expresa.** Devolver `NEEDS_USER_DECISION` citando ambos
  textos. No descartar el hallazgo por cuenta propia. En un run autónomo gana la regla.
- **`Pre-resolved questions` registra que el usuario aceptó no cumplir esa regla.** Ya está decidido: `SKIP` citando el
  acuerdo, sin volver a preguntar.

Ejemplo: el prototipo muestra un botón de guardar deshabilitado sin explicar por qué, y `REVIEW.md` pide
un mensaje junto al campo que falta. El prototipo no acordó ocultar el mensaje, así que se agrega.

## Cuándo preguntar

En un run interactivo, devolver `NEEDS_USER_DECISION` sólo si se cumple al menos una condición:

- Mantener algo aprobado en el spec o el grill causaría un defecto real (una regresión, un riesgo
  de seguridad o de datos), o una regla del repositorio obliga a cambiar un acuerdo. Si alguien
  sólo pide algo distinto de lo aprobado, mantener lo aprobado sin preguntar.
- Cambia el alcance o un comportamiento visible para el usuario, ninguna fuente de la lista lo
  determina y las opciones llevan a resultados materialmente distintos para él.
- Es irreversible o de alto riesgo: pérdida o migración de datos existentes en ambientes
  compartidos, dinero, seguridad o permisos, o compromisos con sistemas externos.

En cualquier otro caso, decidir y seguir. Al preguntar, explicar por qué no se pudo deducir,
recomendar una respuesta y agrupar las preguntas pendientes de la misma etapa en una sola pausa.
En un run autónomo nunca se pregunta: ver [autonomous-mode.md](autonomous-mode.md).
En un run con `Canal del PM`, se le pregunta a su supervisor: ver [pm-channel.md](pm-channel.md).

## Registro

Registrar cada decisión tomada sin aprobación del usuario en
`.local-runtime/issue-delivery-orchestrator/<run-id>/decisions.md`: etapa, pregunta, decisión,
fuente que la determinó y alternativas descartadas. No registrar lo que el usuario ya aprobó en el
grill. Los workers devuelven sus decisiones al principal, que es quien escribe el archivo.

## Resumen final

El mensaje final del run, y el de cada handoff posterior, incluye la sección "Decisiones tomadas
sin tu aprobación". Por cada decisión de `decisions.md` que el usuario no haya visto en un resumen
anterior, una línea con la decisión, la razón y la etapa. Terminar con la ruta del archivo. Si no
hubo, decirlo en una línea. Es informativo: no se pregunta nada.
