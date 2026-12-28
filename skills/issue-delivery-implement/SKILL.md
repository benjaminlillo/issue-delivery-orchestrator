---
name: issue-delivery-implement
description: "Implementar o reparar un ticket aprobado con alcance YAGNI, obediencia a las reglas del repositorio, seguimiento exacto del spec, validaciones enfocadas del repositorio y un commit local por ticket o causa raíz. Usar también ante ajustes dentro de Issue Delivery Orchestrator; exigir revisión UI en delivery full o refresco verificable del runtime en manual-runtime."
---

# Implement

En un run autónomo (`autonomy: autonomous` en `status`), seguir [autonomous-mode.md](../issue-delivery-orchestrator/references/autonomous-mode.md) en lugar de pedir una decisión al usuario.

Implementar una unidad de trabajo a la vez. Exigir como entrada el spec vigente —incluyendo
`Architecture Constraints`—, ticket o finding, SHA inicial y criterios de aceptación. Aplicar las
reglas del repositorio según [repo-rules.md](../issue-delivery-orchestrator/references/repo-rules.md) y leer las fuentes
arquitectónicas citadas por el spec antes de editar.

Leer [validation.md](references/validation.md) antes de calcular o ejecutar validaciones.

## Delimitar

1. Inspeccionar código, tests y patrones existentes.
2. Verificar si el comportamiento ya está satisfecho. En ese caso devolver `NO_OP` con evidencia y validación; no crear commit vacío.
3. Identificar la solución mínima compatible con el spec. No añadir abstracciones, compatibilidad ni defensas especulativas.
4. Tratar los criterios `UX-NNN` y `UXD-NNN` del ticket como requisitos de aprobación: cumplir el
   comportamiento, los estados y textos acordados, y el diseño según su fuente. Cuando la fuente sea
   `Consistency`, reutilizar los componentes, espaciados y estilos de los hermanos nombrados y de la
   app; no introducir una estética propia. Cuando la fuente sea `Prototype`, usar como referencia
   visual las capturas aprobadas y la carpeta del prototipo que vienen en el paquete, pero
   construir con los componentes reales del producto; no copiar el HTML ni el CSS del mock. Si sus
   medidas difieren de las de los componentes reales, mandan los componentes. Si el
   spec o el prototipo omite algo que exige una regla del repositorio, incluido `REVIEW.md`, cumplir la
   regla y devolver la diferencia al principal para que la registre.
5. Tratar las `Architecture Constraints` aprobadas como contrato vinculante. Si el pedido o el spec
   contradicen una regla aplicable del repositorio o una fuente arquitectónica citada, no editar. Devolver
   `NEEDS_USER_DECISION` con las fuentes en conflicto.
6. Tratar la sección `Change Diagrams` aprobada como requisito de diseño. Leer la fuente Mermaid
   del estado nuevo de cada diagrama, no la imagen:
   - Componentes: cada nodo existe con ese nombre exacto, ese tipo (`Nombre | tipo`) y dentro del
     contenedor indicado (app y módulo, ruta o carpeta); lo marcado como que sale se elimina; cada
     flecha corresponde a una dependencia real (import, inyección, llamada HTTP o evento).
   - Entidad relación: tablas, columnas y relaciones como en el diagrama, mediante migración.
   - Arquitectura: los recursos y conexiones nuevos quedan declarados donde el repositorio los
     define (Terraform, workflows, configuración de la app).

   Si cumplir el diagrama contradice una regla del repositorio o el código real lo hace imposible,
   no improvisar otra estructura: devolver `NEEDS_USER_DECISION` con el nodo y el motivo.
7. Ante cualquier otra duda, aplicar [decision-policy.md](../issue-delivery-orchestrator/references/decision-policy.md): deducir la respuesta del spec,
   su tabla `Pre-resolved questions`, las reglas y los flujos parecidos de la app, y decidir.
   Devolver `NEEDS_USER_DECISION` sólo en los casos que esa política lista. Devolver al principal
   cada decisión tomada, con su fuente, para el registro del run.
7. Mantener cualquier log, prompt o memoria bajo el directorio del run en `.local-runtime`.

## Implementar

- Respetar la arquitectura y política de auditoría del backend dueño.
- Mantener interfaces pequeñas y cambios localizados.
- Inspeccionar cobertura existente antes de añadir tests; extender un seam estable para comportamiento o riesgo distinto.
- No editar migraciones comprometidas; generarlas con el script del proyecto dueño.
- Mantener llamadas externas fuera de transacciones.
- No alterar archivos ajenos al ticket, salvo que sean indispensables para la causa raíz.
- No pushear.

## Validar

1. Calcular el delta del ticket desde su SHA inicial, incluyendo archivos creados, modificados, renombrados y eliminados.
2. Ejecutar todos los comandos declarados en `## Validation`. En una app iOS nativa en
   `conductor-cloud`, el sandbox no compila iOS: comprobarlo con los builds de EAS de
   [mobile-eas-review.md](../issue-delivery-orchestrator/references/mobile-eas-review.md), dentro de
   su tope y después de correr todo lo que sí corre en el sandbox.
3. Usar el mecanismo existente del repositorio para calcular proyectos o paquetes afectados por ese
   delta y sus dependientes. En un workspace Nx, aplicar el procedimiento de `validation.md`.
4. Ejecutar typecheck sólo para proyectos afectados que lo expongan.
5. Ejecutar unit tests sólo para proyectos afectados que los expongan.
6. No ejecutar lint, E2E ni validación de todo el repo salvo comando focalizado explícito del ticket.
7. Reparar y repetir hasta tres ciclos. Si sigue rojo, devolver `BLOCKED` con logs reales.
8. No reparar fallos demostrablemente presentes en el SHA integrado de la branch target del run;
   reportarlos como base failures.
9. Redirigir la salida de tests, typecheck y builds a archivos bajo
   `.local-runtime/issue-delivery-orchestrator/<run-id>/logs/` y leer sólo el resumen y las
   fallas. No volcar logs completos al contexto.

Como worker del orquestador, recibir el paquete `ticket`: spec, ticket o finding, SHA inicial,
validación y los tickets ya aceptados. Seguir los patrones de esos commits previos. En una
reparación, revisar el SHA y la evidencia del intento anterior antes de editar para no repetir un
enfoque fallido. Entregar al principal un resultado breve: estado, commit, validaciones y gates
pendientes, con rutas a logs en lugar de su contenido. El principal coordina las revisiones
posteriores y el handoff; no lanzarlos desde este worker.

## Reparaciones posteriores a Implement

Cuando el input sea un ajuste, corrección o reporte de algo que no funciona, cualquiera sea su origen:

1. Convertir el reporte en un escenario de aceptación reproducible y listar las historias afectadas.
2. Implementar y ejecutar la validación enfocada habitual.
3. Leer `handoffMode` del estado del run. Antes de cualquier revisión UI, el skill padre debe repetir `merge-target` cuando la reparación pueda haber quedado detrás de `target`, ejecutar el reviewer local independiente y exigir `local-review=PASS` para el HEAD final. En `full`, marcar la salida como `UI_REVIEW_REQUIRED` y
   entregar el SHA candidato, escenario y superficies afectadas al reviewer fijado por el modo. En
   `manual-runtime`, marcarla como `FINAL_RUNTIME_RESET_REQUIRED` y entregar el SHA y los
   servicios afectados al orquestador.
4. En `full`, invocar `issue-delivery-browser-review` en modo `codex` o
   `issue-delivery-playwright-review` en los demás modos, después del último cambio. Para runs legacy, usar el `reviewerMethod`
   existente. No concluir ni hacer handoff mientras no exista un PASS de ese reviewer para el
   mismo SHA. En `manual-runtime`, no invocar un reviewer: detener los
   procesos previos, reemplazar el Local Runtime, levantar de nuevo las apps, verificar endpoints y
   precargar las páginas afectadas y exigir un nuevo `final-runtime-handoff.json` sobre ese SHA
   antes de entregar los links al usuario.
5. Si la revisión falla, usar el finding como nueva entrada de reparación y repetir, hasta el límite de cinco ciclos administrado por `issue-delivery-orchestrator`.
6. Invalidar el PASS previo ante cualquier edición posterior capaz de afectar el flujo.

En `full`, no omitir la revisión UI porque el cambio parezca trivial, sea backend, provenga de
review/Actions, tenga tests verdes o no estuviera modelado como historia UI. El skill padre debe
crear un escenario `REPAIR-<n>` y verificar el comportamiento por la UI real; si eso es imposible,
devolver `BLOCKED` en lugar de declarar éxito. La excepción `manual-runtime` sólo sustituye ese gate
por salud del runtime y un handoff honesto; nunca permite declarar la UI aprobada.

## Entregar

Antes del commit, devolver:

- Archivos del delta.
- Proyectos o paquetes afectados.
- Comandos ejecutados y resultados.
- Tests no ejecutados y razón.
- Historias UI invalidadas por el cambio.
- Estado del gate: `UI_REVIEW_REQUIRED`, `FINAL_RUNTIME_RESET_REQUIRED`, `PASS` o `BLOCKED`,
  incluyendo reviewer o runtime según corresponda.

Crear un commit descriptivo sólo cuando todo lo atribuible al ticket esté verde. Para una reparación de review, usar un commit por causa raíz; agrupar únicamente findings inseparables.

Durante Refactor, limitar cambios al allowlist entregado. Salir de él sólo para una violación concreta de una regla del repositorio y registrar regla, path y razón.
