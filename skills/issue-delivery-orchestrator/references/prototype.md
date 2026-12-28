# Prototipo de UI durante el grill

Las decisiones de UI y UX acordadas sólo con palabras suelen cambiar cuando el usuario prueba el
resultado al final del run. El prototipo las vuelve concretas antes del spec: un mock barato que el
usuario mira y comenta, y que se aprueba junto con los criterios `UX-NNN` y `UXD-NNN`.

## Cuándo

- Siempre que el cambio tenga historias de UI, después de conversar la experiencia de usuario y
  antes de presentar el spec.
- Se omite si el usuario dice "sin prototipo", si no hay cambios de UI, o en un run autónomo.
  Registrar la omisión con
  `python3 <plugin-root>/scripts/issue-delivery <issue> prototype-approve --skip-reason "<motivo>"`.

## Qué decide y qué no

El usuario revisa en el prototipo el comportamiento general de la solución y, a grandes rasgos, cómo se
ve. No aprueba con él medidas exactas. Los errores visuales que aparezcan después en la app real los
encuentra y repara el run, sin preguntarle.

Hacerlo en HTML, fuera de la app, es una excepción permanente que el usuario aceptó a las reglas del
repositorio que piden preparar las propuestas de UI dentro de la app real, como `docs/rules/ui.md` en
TurboShop. No volver a preguntarla ni registrarla en cada spec. Si una decisión depende de una medida
exacta, por ejemplo si un texto cabe en una columna, medirla en la app real.

## Construirlo barato

Todo vive en `.local-runtime/issue-delivery-orchestrator/<run-id>/prototype/`, fuera del código
del producto. No levantar el Local Runtime, la app ni el backend.

- Elegir la forma más barata que muestre la decisión: HTML estático con JavaScript mínimo para
  las interacciones acordadas. Usar una app propia sólo si el flujo lo exige.
- Que se parezca a la app real lo más posible. Partir del código de la página que cambia o de su
  hermana más cercana, no de memoria: copiar su estructura, sus clases y las de los componentes que
  usa, incluidos los compartidos, y duplicar en el mock los que haga falta. Mostrar la pantalla
  completa, con su navegación y encabezado, y no sólo la pieza nueva. No importar código del producto
  ni editarlo.
- Reutilizar los estilos de la app: sus colores, tipografía, espaciados, radios, sombras e íconos. No
  inventar valores ni componentes si la app ya tiene uno. En una app móvil, tomar los valores de su
  tema y usar el ancho de un teléfono.
- En una app web, generar sus estilos reales con el Tailwind del repositorio. En TurboShop, crear
  `prototype/tailwind.config.js` que extienda la config de la app y apunte `content` al mock, y
  compilar el CSS global de la app:

  ```js
  const app = require('<worktree>/apps/<app>/tailwind.config.js');
  module.exports = { ...app, content: ['<prototype-dir>/**/*.html'] };
  ```

  ```bash
  node_modules/.bin/tailwindcss -c <prototype-dir>/tailwind.config.js \
    -i apps/<app>/src/app/global.css -o <prototype-dir>/styles.css
  ```

- Usar datos falsos realistas y variados, suficientes para ver el cambio en uso y no con un solo
  registro. Mostrar los estados acordados (vacío, carga, error, éxito, permisos), por ejemplo con un
  selector de estado visible sólo en el prototipo.
- Elegir el rol de usuario que usa la función y mostrar sólo el menú y las acciones que el código le
  permite a ese rol.
- Antes de mostrarlo por primera vez, abrirlo en Chrome headless, mirar una captura y compararla con el
  código de la pantalla real. Corregir estilos que no cargaron, íconos que faltan y diferencias con los
  componentes hermanos.
- Antes de mostrarlo, revisarlo contra las reglas de UI del repositorio: la sección de frontend de
  `REVIEW.md`, los `docs/rules/` de UI y formularios que apliquen y el `AGENTS.md` de la app. Corregir
  el mock donde no las cumpla. Por ejemplo, un botón de guardar deshabilitado muestra junto al campo
  qué falta. Repetir la revisión antes de tomar las capturas aprobadas.
- Si el usuario pide algo que contradice una de esas reglas, decírselo antes de aprobar. Si lo
  mantiene, registrar la excepción en `Pre-resolved questions`.

## Mostrarlo e iterar

- En `conductor-cloud`, ejecutar
  `python3 <plugin-root>/scripts/issue-delivery <issue> prototype-open --path <prototipo>/index.html`.
  El motor sirve la carpeta del prototipo y la comparte en el preview URL del workspace con
  `conductor preview set`. Entregar al usuario la `url` que devuelve: la abre en su navegador con
  su sesión de Conductor. El workspace tiene un solo preview URL; el prototipo lo ocupa mientras se
  itera.
- Si Conductor no comparte el preview, reintentar una vez y luego usar `--desktop`, que abre el
  prototipo en Chrome en el escritorio de Conductor. Ese modo exige el escritorio abierto: si el
  motor responde que no lo está, pedir al usuario que lo abra desde la app y esperar su aviso.
- En `t3-runner`, ejecutar el mismo `prototype-open`: el motor sirve la carpeta, la registra en el
  gate del runner y devuelve en `url` un link de un solo uso que abre el prototipo (también desde el
  celular). Entregar ese link y, si vence, repetir `prototype-open` para emitir otro. Ver
  [t3-runner.md](t3-runner.md). En `paseo-runner` funciona igual; ver
  [paseo-runner.md](paseo-runner.md).
- En los otros modos, entregar la ruta del archivo para que el usuario lo abra en su navegador.
- No tomar más capturas ni videos mientras se itera. Tras cada comentario, ajustar el mock y
  recompilar el CSS si cambiaron clases. El servidor entrega siempre la versión actual: basta con
  pedir al usuario que recargue. Ejecutar otra vez `prototype-open` sólo para mostrar otra página.

## Aprobarlo

Cuando el usuario apruebe:

1. Tomar capturas PNG de cada estado acordado con Chrome headless del workspace, a 1440x900,
   en `prototype/approved/`.
2. Escribir `prototype/approved/manifest.json` con `{"screenshots": [{"title", "path"}]}` y
   ejecutar `prototype-approve --manifest <ruta>`. El motor sube las capturas a la issue de Linear,
   en la sección "Prototipo aprobado", y registra el prototipo en el estado del run.
3. En `User Experience Acceptance`, usar `Prototype: <título de la captura>` como fuente de cada
   fila `UXD` que el prototipo define.

## Antes del run

Un PM puede construir y aprobar el prototipo con el usuario antes de despachar la issue. Lo construye
igual, en `.local-runtime/issue-delivery-orchestrator/pm-draft-<ISSUE>/prototype/` de su propio
workspace, y usa `prototype-open --draft` y `prototype-approve --draft`, que funcionan sin un run. El
run lo adopta después con `prototype-adopt`, como indica
[pre-approved-spec.md](pre-approved-spec.md).

## Después del grill

- Implement recibe en su paquete la carpeta del prototipo y las capturas aprobadas como
  referencia visual. Implementa según el spec, con los componentes reales del producto; no copia
  el HTML ni el CSS del mock.
- La revisión UI final compara el resultado con las capturas aprobadas en cada fila `UXD` con
  fuente `Prototype` y reporta las diferencias visibles como fallos.
  Una diferencia registrada en `decisions.md` por cumplir una regla del repositorio no es un fallo.
