# Apps móviles en Conductor Cloud: revisión y demo con Expo EAS

Aplica sólo en modo `conductor-cloud` y sólo a historias de una app móvil nativa, Android o iOS. El
sandbox de Conductor es Linux sin KVM: no puede correr un emulador Android ni compilar iOS. Se
decidió usar Expo EAS para eso porque los IDO del usuario corren en Conductor (SPEC-PRO-845,
SPEC-PRO-846). En otros modos, bloquear las historias móviles y pedir una decisión al usuario.

## Qué corre dónde

| En el sandbox del run | En Expo EAS (con cuota) |
| --- | --- |
| Tests de lógica compartida en JVM, lint, builds de Android mientras se programa | Builds de iOS para comprobar que compila, con tope |
| Local Runtime con el backend de la app | Revisión final: build de pruebas, emulador o simulador y flujos de Maestro, por plataforma |

Expo cobra por uso. Usar EAS sólo para lo que el sandbox no puede: compilar iOS y correr la app en
un emulador o simulador. Nunca lanzar un workflow para probar lógica, explorar o compilar Android.

## Fuentes del repositorio

Los workflows, perfiles de build, inputs, flujos de Maestro y comandos los define la app: leer
`apps/<app>/AGENTS.md` y las reglas del repositorio (en TurboShop, `docs/rules/kotlin.md` y
`docs/rules/swift.md`) antes de empezar. Si faltan, bloquear y pedirlos; no inventar un workflow.

## Requisitos

- `EXPO_TOKEN` en el entorno. Sin él, bloquear con `block` y pedir al usuario que lo agregue en las
  variables de Conductor.
- `npx --yes eas-cli@latest whoami` responde con la cuenta del proyecto.
- `cloudflared` disponible. Si no está, descargar el binario oficial de Linux a un directorio
  ignorado del run, sin tocar archivos versionados.
- JDK y Android SDK para los builds locales. Si faltan, instalarlos fuera del repositorio o bloquear
  con el motivo.

## Builds de iOS para comprobar que compila

Como el sandbox no compila iOS, mientras programa el run puede lanzar builds de simulador en EAS
sólo para comprobar que el código compila:

- Usar el perfil que define la app para esto (en Grid, `e2e-ios`), con `eas build` o el workflow que
  indiquen sus reglas.
- Tope: el que fije el spec; si no fija uno, 5 builds por run. No cuentan para el tope de la
  revisión final.
- Antes de cada build, correr en el sandbox todo lo que sí se puede: tests de la lógica compartida en
  JVM, lint y la compilación de Android. No lanzar un build para descubrir errores que el sandbox ya
  podía mostrar.
- Agrupar los cambios: un build por ronda de correcciones, no uno por archivo.
- Leer el log del build fallido, corregir en el sandbox y recién ahí lanzar el siguiente.
- Al llegar al tope sin compilar, bloquear con el último error y pedir la decisión del usuario.
- Llevar la cuenta en el directorio del run y reportarla en el mensaje final.

## Revisión final y demo

Correr la revisión una vez por plataforma del alcance, al final, sobre el SHA final y con el Local
Runtime del run levantado. No lanzarla en cada commit.

1. Levantar el Local Runtime y comprobar que el backend de la app responde en local.
2. Abrir un túnel temporal hacia ese backend:
   `cloudflared tunnel --url http://localhost:<puerto> --no-autoupdate`, en segundo plano, con su
   log en el directorio del run. Registrar su PID con `register-process`. Tomar la URL
   `https://*.trycloudflare.com` del log y comprobar que responde.
3. Lanzar el workflow de la primera plataforma que define la app (en Grid, `e2e-android.yml`),
   pasándole la URL del túnel como input:

   ```bash
   npx --yes eas-cli@latest workflow:run <ruta del workflow> -F <input>=<url del túnel> --wait --json --non-interactive
   ```

4. Con el resultado, revisar el estado de cada job con `workflow:view <id> --json` y sus logs con
   `workflow:logs <id>`. Descargar el artefacto "Maestro Test Results" (capturas y video de
   `record_screen`) a un directorio de evidencia por plataforma. Si la CLI no entrega la URL del
   artefacto, bloquear y explicar qué falta, sin abrir otra vía.
5. Si el alcance incluye otra plataforma, reiniciar la base del Local Runtime con el comando que
   definan las reglas del repositorio, para liberar las identidades de prueba que usó la plataforma
   anterior. Comprobar que el backend responde y que el túnel sigue activo, o abrir uno nuevo. Lanzar
   el workflow de la otra plataforma (en Grid, `e2e-ios.yml`, cuyo job `maestro` corre en un worker
   macOS) y descargar sus resultados igual. Cuando un cambio en los flujos compartidos de Maestro se
   hizo para iOS, correr también Android para comprobar que siguen pasando ahí.
6. Cerrar el túnel apenas terminen los workflows.
7. Revisión UI: comparar cada captura de Maestro con su fila `UXD`, con la captura del prototipo
   aprobado y, si hay dos plataformas, con la misma pantalla de la otra. Comparar cada flujo con su
   fila `UX`. Aplicar "Criterios de experiencia de usuario" del reviewer del modo, también para los
   errores visuales que el prototipo no muestra. Registrar PASS o FAIL por historia y plataforma con la captura como evidencia, con el
   mismo contrato de evidencia que el reviewer del modo.
8. Demo: el video de `record_screen` de cada plataforma es su demo. Guardarlos en el directorio del
   run, copiarlos a `.context/demos/` y entregarlos según [demo-video.md](demo-video.md). Si un
   workflow no grabó video, la demo de esa plataforma es `FAILED` con ese motivo; no grabar otra por
   fuera.

## Fallos y cuota

- Si falla un flujo por la app, reparar en el sandbox con la validación local y volver a lanzar el
  workflow de esa plataforma una vez, sobre el nuevo SHA.
- Si falla por infraestructura (túnel, build de EAS, emulador o simulador), reintentar una vez. Si
  vuelve a fallar, bloquear con el motivo en vez de seguir gastando.
- Como máximo tres ejecuciones de la revisión final por plataforma y por run, además de los builds
  de compilación de iOS. Para pasar de ahí, pedir la decisión del usuario.
- Informar en el mensaje final cuántos builds de compilación y cuántas ejecuciones de revisión se
  usaron por plataforma, y su resultado.
