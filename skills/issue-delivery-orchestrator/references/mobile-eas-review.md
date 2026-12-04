# Apps móviles en Conductor Cloud: revisión y demo con Expo EAS

Aplica sólo en modo `conductor-cloud` y sólo a historias de una app móvil nativa (hoy Android). El
sandbox de Conductor no tiene KVM, así que no puede correr un emulador. Se decidió revisar la UI
móvil en Expo EAS porque los IDO del usuario corren en Conductor (SPEC-PRO-845). En otros modos,
bloquear las historias móviles y pedir una decisión al usuario.

## Qué corre dónde

| En el sandbox del run | En Expo EAS (con cuota) |
| --- | --- |
| Compilar, tests unitarios, lint y builds de Android mientras se programa | Build del APK de pruebas, emulador Android y flujos de Maestro de la revisión final |
| Local Runtime con el backend de la app | Nada más |

Expo cobra los workflows por uso. Usar EAS sólo para lo que el sandbox no puede: correr la app en un
emulador. Nunca lanzar un workflow para compilar, probar lógica o explorar.

## Fuentes del repositorio

El workflow, sus inputs, los flujos de Maestro y los comandos de build los define la app: leer
`apps/<app>/AGENTS.md` y las reglas del repositorio (en TurboShop, `docs/rules/kotlin.md`) antes
de empezar. Si faltan, bloquear y pedirlos; no inventar un workflow.

## Requisitos

- `EXPO_TOKEN` en el entorno. Sin él, bloquear con `block` y pedir al usuario que lo agregue en las
  variables de Conductor.
- `npx --yes eas-cli@latest whoami` responde con la cuenta del proyecto.
- `cloudflared` disponible. Si no está, descargar el binario oficial de Linux a un directorio
  ignorado del run, sin tocar archivos versionados.
- JDK y Android SDK para los builds locales. Si faltan, instalarlos fuera del repositorio o bloquear
  con el motivo.

## Revisión final y demo

Correr el workflow una sola vez por intento, al final, sobre el SHA final y con el Local Runtime
del run levantado. No lanzarlo en cada commit.

1. Levantar el Local Runtime y comprobar que el backend de la app responde en local.
2. Abrir un túnel temporal hacia ese backend:
   `cloudflared tunnel --url http://localhost:<puerto> --no-autoupdate`, en segundo plano, con su
   log en el directorio del run. Registrar su PID con `register-process`. Tomar la URL
   `https://*.trycloudflare.com` del log y comprobar que responde.
3. Lanzar el workflow que define la app, pasándole la URL del túnel como input:

   ```bash
   npx --yes eas-cli@latest workflow:run <ruta del workflow> -F <input>=<url del túnel> --wait --json --non-interactive
   ```

4. Con el resultado, revisar el estado de cada job con `workflow:view <id> --json` y sus logs con
   `workflow:logs <id>`. Descargar el artefacto "Maestro Test Results" (capturas y video de
   `record_screen`) al directorio de evidencia del run. Si la CLI no entrega la URL del artefacto,
   bloquear y explicar qué falta, sin abrir otra vía.
5. Cerrar el túnel apenas termine el workflow.
6. Revisión UI: comparar cada captura de Maestro con su fila `UXD` y con la captura del prototipo
   aprobado, y cada flujo con su fila `UX`. Registrar PASS o FAIL por historia con la captura como
   evidencia, con el mismo contrato de evidencia que el reviewer del modo.
7. Demo: el video de `record_screen` es la demo. Guardarlo en el directorio del run, copiarlo a
   `.context/demos/` y entregarlo según [demo-video.md](demo-video.md). Si el workflow no grabó
   video, la demo es `FAILED` con ese motivo; no grabar otra por fuera.

## Fallos y cuota

- Si falla un flujo por la app, reparar en el sandbox con la validación local y volver a lanzar el
  workflow una vez, sobre el nuevo SHA.
- Si falla por infraestructura (túnel, build de EAS, emulador), reintentar una vez. Si vuelve a
  fallar, bloquear con el motivo en vez de seguir gastando.
- Como máximo tres ejecuciones del workflow por run. Para pasar de ahí, pedir la decisión del
  usuario.
- Informar en el mensaje final cuántas ejecuciones de EAS se usaron y su resultado.
