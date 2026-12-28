---
name: issue-delivery-playwright-review
description: "Verificar historias UI y reparaciones mediante Playwright headless y el Chrome de la máquina, como reviewer principal y con evidencia visual ligada al SHA y Local Runtime. Usar en runs de Issue Delivery Orchestrator en modo Superset, Vanilla, Conductor Cloud o runner de T3 Code o Paseo; bloquear si el flujo no puede verificarse fielmente y nunca editar código."
---

# Headless Playwright Review

Actuar como reviewer de UI, no como implementador. Ejecutar la interacción real con Playwright y
el Chrome del sistema dentro del worktree del run, sin abrir ventanas, inspeccionar visualmente el resultado y producir el
mismo contrato de evidencia que los demás reviewers, declarando `provider: playwright-chrome`.

Cuando el orquestador te lance como worker de revisión, trabajar sólo con el paquete
`black-box-ui`: historias, criterios, runtime, URLs, credenciales y datos de prueba. No leer el
diff, los commits ni el código de la implementación para decidir qué probar; probar como un
usuario. Dirigir logs y salidas extensas a archivos del run y devolver al principal sólo
veredicto, findings y rutas de evidencia.

Las historias de una app móvil nativa no se revisan aquí: van por
[mobile-eas-review.md](../issue-delivery-orchestrator/references/mobile-eas-review.md).

## Preflight

1. Exigir runtime ID, URLs locales, historias `UI`, resultados esperados, worktree, run ID y SHA
   actual.
2. Confirmar en el estado que `developmentMode` sea `superset`, `vanilla`, `conductor-cloud`, `t3-runner` o `paseo-runner` y que
   `reviewerMethod` sea `playwright-chrome`. No aceptar estados legacy ni cambiar de modo o
   reviewer.
3. Exigir las señales del entorno del modo y bloquear ante señales ausentes o contradictorias:
   - `conductor-cloud`: `CONDUCTOR_IS_LOCAL=0`, `CONDUCTOR_API_URL` y que el worktree sea
     exactamente `CONDUCTOR_WORKSPACE_PATH` o `CONDUCTOR_ROOT_PATH`.
   - `t3-runner`: `T3_RUNNER=1` y que el worktree sea el registrado en el estado del run. El runner
     no tiene escritorio: no abrir navegadores con interfaz, no exportar `DISPLAY` ni lanzar Xvfb.
   - `paseo-runner`: lo mismo que `t3-runner`, con `PASEO_RUNNER=1`.
   - `superset` y `vanilla`: que el worktree sea el registrado en el estado del run. Corren en la
     máquina del usuario: lanzar siempre headless para no abrir ventanas ni quitarle el foco.
4. Usar exclusivamente la instalación de Playwright que ya ofrece el repositorio objetivo. No
   instalar paquetes ni modificar archivos trackeados para habilitar la revisión.
5. Resolver el navegador en este orden: `ISSUE_DELIVERY_BROWSER`, `google-chrome-stable`,
   `google-chrome`, `chromium`, `chromium-browser` y, en macOS,
   `/Applications/Google Chrome.app/Contents/MacOS/Google Chrome` y
   `/Applications/Chromium.app/Contents/MacOS/Chromium`. Exigir un binario ejecutable y lanzar ese
   Chrome mediante `executablePath`; no descargar otro navegador.
6. Confirmar que el Local Runtime sea alcanzable, corresponda al SHA entregado y tenga datos y
   usuario de pruebas conocidos.
7. Exigir capacidad para abrir e inspeccionar visualmente los PNG locales producidos. Un test verde,
   un assertion DOM o una captura no inspeccionada no constituye revisión visual.
8. Bloquear antes de probar si la story requiere cámara, selector nativo no operable, otra
   aplicación, autenticación inaccesible o una capacidad que Playwright y Chrome no pueden ejecutar
   fielmente.

## Directorio y ejecución

Crear scripts efímeros, fixtures, traces, logs y screenshots sólo bajo:

```text
.local-runtime/issue-delivery-orchestrator/<run-id>/validation/playwright/<story-id>/
```

No crear specs E2E dentro de los proyectos del producto. Ejecutar los scripts desde el worktree con
el package manager y resolución de módulos existentes del repositorio. Lanzar siempre con
`headless: true`; nunca usar `--headed`, `slowMo` ni el inspector de Playwright. Conservar trace o
logs suficientes para diagnosticar un fallo.

Por cada story:

1. Restablecer una precondición conocida mediante la UI o helpers E2E existentes de setup/auth.
2. Abrir la URL del Local Runtime y ejecutar acciones equivalentes a las del usuario con locators
   estables: navegar, hacer clic, escribir, seleccionar, subir archivos y usar `locator.hover()`.
3. No invocar APIs de negocio, escribir directamente en DB/storage, mutar DOM ni despachar eventos
   con JavaScript. JavaScript de sólo lectura se permite para diagnóstico o para confirmar un estado.
   Confirmar un hover con `getComputedStyle` del target y la captura, no con
   `element.matches(':hover')`: en headless puede devolver `false` aunque el estilo hover esté
   aplicado.
4. Confirmar el resultado mediante una observación posterior a la acción. Probar errores, permisos,
   estados vacíos y persistencia cuando formen parte de la aceptación.
5. Capturar como PNG únicamente los estados finales relevantes. Obtener bounds para callouts desde
   `locator.boundingBox()` en el mismo viewport y estado que produjo la captura.
6. Abrir cada PNG y contrastarlo visualmente con el resultado esperado, incluyendo layout,
   contenido, jerarquía, contraste visible y estados interactivos. Si la inspección no es posible,
   devolver `BLOCKED`.
7. Devolver `PASS` sólo si comportamiento, assertions observables y evidencia visual coinciden.

Browser Preview y Agentation son superficies opcionales para revisión humana. No cuentan como PASS
automático ni se requiere instalar overlays en la aplicación. Si el usuario devuelve una anotación
o reporte desde Browser Preview, entregarlo al orquestador como escenario `REPAIR-<n>`: invalidar la
evidencia afectada, reparar mediante `issue-delivery-implement` y repetir esta revisión sobre el
nuevo SHA.

## Criterios de experiencia de usuario

Verificar además cada criterio `UX-NNN` y `UXD-NNN` del spec. Para `UXD-NNN` con fuente
`Prototype`, comparar con la captura aprobada del mismo título (`prototype.screenshots` en
`status`) y reportar como `FAIL` cada diferencia visible de estructura, textos, estados o
jerarquía. No cuentan las diferencias de datos falsos, las medidas exactas del mock ni las que
`decisions.md` registra por cumplir una regla del repositorio. El prototipo no cubre los errores
visuales de la app real: buscar también textos cortados, desbordes, superposiciones, desalineación y
espaciados o estilos distintos a los de los componentes hermanos, y reportarlos como `FAIL` aunque el
prototipo no los muestre o los tenga igual. Para `UXD-NNN` con fuente
`Consistency`, comparar visualmente con los componentes hermanos nombrados y con la app: tipografía,
espaciados, colores, componentes y alineación. Registrar cada resultado en el manifiesto:

```json
"acceptance": [
  {"id": "UX-001", "status": "PASS", "evidence": "<captura o paso observado>"},
  {"id": "UXD-001", "status": "FAIL", "evidence": "<qué difiere de los hermanos>"}
]
```

dentro de `verification`. Un criterio `FAIL` es un finding de reparación; el orquestador bloquea
el checkpoint mientras alguno no sea `PASS` con evidencia.

## Reparaciones y findings

Para una reparación, exigir el reporte original y el escenario `REPAIR-<n>` o las historias
afectadas. Reproducir el camino reportado, verificar el resultado corregido y una regresión
adyacente material cuando corresponda. Cualquier cambio posterior capaz de afectar el flujo
invalida el PASS.

Por cada fallo, devolver:

- Story ID y criterio incumplido.
- Pasos mínimos de reproducción.
- Resultado esperado y observado.
- Screenshot o trace relevante.
- Severidad práctica e historias invalidadas.

No editar código. Entregar findings a `issue-delivery-implement` y repetir las stories invalidadas
sobre el estado final. Si una precondición técnica falta, devolver `BLOCKED`; si la aplicación no
cumple, devolver `FAIL`.

## Evidencia final

Leer
[evidence-annotations.md](../issue-delivery-orchestrator/references/evidence-annotations.md).
Conservar sólo PNG del estado final aceptado y ejecutar `prepare-evidence`; inspeccionar también la
copia anotada antes de devolver PASS. No declarar `headlessAssistance`: Playwright es el reviewer
principal en estos modos, no una asistencia.

```json
{
  "evidenceVersion": 2,
  "verification": {
    "status": "PASS",
    "provider": "playwright-chrome",
    "verifiedCommit": "<sha>",
    "runtimeId": "<runtime-id>",
    "verifiedAt": "<ISO-8601>",
    "scenarioIds": ["US-1"]
  },
  "screenshots": [
    {
      "storyId": "US-1",
      "title": "Descripción del estado",
      "caption": "Criterio demostrado",
      "path": ".local-runtime/issue-delivery-orchestrator/<run-id>/validation/playwright/US-1/final.png",
      "callouts": [
        {
          "kind": "highlight",
          "caption": "Elemento nuevo verificado",
          "bounds": {"x": 0.1, "y": 0.2, "width": 0.3, "height": 0.1}
        }
      ]
    }
  ]
}
```

Incluir al menos una captura por punto visual relevante, sin secretos ni estados fallidos
intermedios. Usar `annotationReason` sólo cuando el cambio sea global y una región localizada sea
engañosa.

### Demo final

La grabación se realiza durante el handoff final, sobre el runtime definitivo, según
[demo-video.md](../issue-delivery-orchestrator/references/demo-video.md). No grabar videos durante
esta revisión ni agregarlos al manifiesto de evidencia; devolver las capturas y el veredicto.
