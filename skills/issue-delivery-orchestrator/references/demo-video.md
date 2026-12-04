# Demo de la solución al final del run

## Cuándo grabar

Después de levantar y precargar el runtime final, antes de `runtime-handoff`, revisar los tickets,
historias y reparaciones implementados. Grabar siempre que haya al menos un ticket revisable por
UI: incluye cambios de comportamiento observables mediante la interfaz aunque el diseño no cambie.
Si sólo hay cambios internos sin impacto visible ni comportamiento revisable por UI, no grabar y
registrar `SKIPPED` con el motivo. No pedir al usuario elegir herramienta.

Aplica a Codex, Superset, Vanilla, Conductor Cloud y runners de T3 Code y Paseo, tanto en `full` como en `manual-runtime`.
La demo es para que el usuario vea el resultado; no reemplaza las capturas ni aprueba la revisión UI.
En `manual-runtime` se permite automatizar el navegador para esta grabación sin completar Computer
Use. Las restricciones de reviewer de las otras etapas siguen vigentes.

En una app móvil nativa en `conductor-cloud`, la demo es el video que graba el workflow de EAS:
seguir [mobile-eas-review.md](mobile-eas-review.md) y entregar ese video como indica "Grabar y
entregar".

## Precargar el flujo

Antes de activar la grabación, recorrer sin grabar el flujo completo de la demo sobre el mismo
runtime final. Abrir sus páginas y los estados que cargan contenido bajo demanda, como modales,
pestañas y selectores. Esperar a que terminen la compilación, las peticiones y la carga de recursos;
la precarga general de páginas no sustituye este recorrido.

Preparar datos de prueba que permitan repetir el flujo y volver al estado inicial antes de grabar.
Si el recorrido modifica datos, usar otro registro de prueba o restablecerlos mediante los mecanismos
autorizados del runtime. No reiniciar los servicios ni cambiar de runtime entre precarga y grabación.

## Grabar y entregar

- El agente decide herramienta, formato, duración y uno o varios videos según las capacidades
  disponibles. Mostrar las acciones y sus resultados a un ritmo legible, cubriendo los
  tickets revisables por UI. No exigir un proveedor ni un video por historia.
- Capturar la aplicación real corriendo en el runtime final activo del run, con el SHA de
  `finalRuntimeReset` y las URLs de su manifiesto. No usar otro servidor, una build distinta,
  mockups, capturas ensambladas ni videos del runtime previo a `runtime-reset`.
- Usar el login normal y los datos de prueba de ese runtime; no simular respuestas ni alterar
  autenticación o configuración para la demo. Dejar los servicios activos al terminar.
- Guardar grabación, script y logs bajo el directorio ignorado del run. El agente comprueba que
  el archivo finalizó y es reproducible.
- Copiar cada video final a `<worktree>/.context/demos/<ISSUE>-<nombre>.<ext>`, donde `<worktree>`
  es la raíz del workspace del run. Preferir MP4 (H.264) si hay `ffmpeg`; si no, entregar el WebM.
  Comprobar la copia igual que el original. Si `git check-ignore .context/` no la ignora, agregar `.context/` a
  `.git/info/exclude`: el handoff exige un worktree limpio.
- Entregar cada video en el mensaje final como enlace Markdown con la ruta absoluta de esa copia,
  por ejemplo `[Demo de PRO-823](/home/vercel-sandbox/turboshop/.context/demos/PRO-823-solucion.mp4)`,
  con una frase sobre lo que muestra y su duración. Así el usuario lo abre con un clic dentro de
  Conductor. No publicar la demo en una página propia, un servidor del run, el preview URL ni otro
  alojamiento, y nunca entregar sólo un enlace externo, una ruta de `/tmp` o una ruta relativa.
  Si el entorno no es Conductor, entregar igualmente la ruta absoluta de la copia. No
  agregar la demo al manifiesto de `publish-evidence`, a Linear ni a la PR. No hace falta publicarla
  allí. Comprobar la calidad del archivo final según la sección siguiente antes de entregarlo.
- Si no puede grabarse o entregarse tras intentar un método disponible, registrar `FAILED` con
  el impedimento concreto e informarlo en el mensaje final. No simular éxito ni convertir un fallo
  en `SKIPPED`; el runtime saludable puede entregarse aunque la demo haya fallado.

## Cursor y ritmo de las acciones

- Mostrar un cursor visible en el video durante las interacciones. Moverlo hacia cada objetivo
  con una trayectoria suave y tiempo entre posiciones, sin saltos instantáneos. Dejar una pausa
  breve al llegar antes de hacer clic, para que el usuario identifique el control.
- Marcar cada clic en su posición real con un pulso o halo visible, sincronizado con la pulsación.
  Mantenerlo lo suficiente para percibirlo sin tapar el texto ni el resultado. Tras la acción,
  esperar a que aparezca el resultado y dejar tiempo para leerlo antes de continuar.
- El agente elige cómo mostrar y grabar el cursor. Si la herramienta no captura el puntero,
  incorporar una superposición temporal en el navegador de la demo, ligada a los movimientos y
  clics reales. No modificar el código del producto. La superposición no debe interceptar eventos,
  alterar el comportamiento de la app ni mostrar clics que no ocurrieron.
- Mantener cursor e indicador de clic visibles tras navegar, abrir modales o cambiar de página.
  Usar las coordenadas actuales del objetivo después de desplazamientos o cambios de diseño, y
  mostrar primero el control antes de acercar el cursor y pulsarlo. Las acciones de teclado no
  deben representarse como clics.

## Comprobar el video final

- Cerrar y finalizar la grabación antes de comprobarla. Medir la duración real del archivo con las
  herramientas disponibles, por ejemplo metadatos del reproductor o `ffprobe`. No deducirla del
  tiempo del script. Comprobar que contiene el recorrido completo y su resultado final, sin cortes
  prematuros ni esperas de compilación que dominen la demo. El agente decide la duración adecuada
  para el flujo; no hay un límite fijo.
- Inspeccionar fotogramas del archivo final al inicio, al final y en las acciones y resultados
  importantes, con sus tiempos. Comprobar resolución, encuadre y tamaño del texto, y que botones,
  mensajes y cambios se distingan al tamaño de reproducción previsto. Usar la reproducción o los
  tiempos de esos estados para comprobar que duran lo suficiente para leerlos y seguir las acciones.
  Las capturas de la página tomadas durante el script no verifican el archivo de video final.
- Comprobar en el archivo final que el cursor se ve, se desplaza con suavidad y marca los clics
  sobre los controles correctos. Inspeccionar la reproducción o una secuencia de fotogramas con
  tiempos alrededor de las pulsaciones, también después de navegar o abrir modales. Un fotograma
  aislado no demuestra movimiento suave ni un ritmo que permita seguir el flujo. Si el cursor o
  los clics no se ven, o las acciones resultan demasiado rápidas, ajustar y volver a grabar.
- Esta inspección verifica la calidad de la grabación; no repite la revisión funcional ni aprueba
  historias. Guardar la duración medida, los tiempos inspeccionados y el resultado en un registro
  breve junto al video, sin incorporar todos los fotogramas al contexto del orquestador.
- Si el video queda truncado, demasiado rápido o ilegible, ajustar la grabación y repetirla.
  Comprobar nuevamente el archivo que se entregará, también tras convertirlo o editarlo. Si no se
  puede obtener o verificar un video legible, registrar `FAILED` con el motivo concreto.
- Incluir la duración comprobada junto al enlace del video en el mensaje final de la sesión.

## Resultado en el input de runtime-handoff

```json
{
  "services": [{"name": "shops-app"}],
  "warmup": "<ruta a validation/warmup.json>",
  "demoVideo": {
    "status": "RECORDED",
    "verifiedCommit": "<HEAD>",
    "runtimeId": "<runtime final activo>",
    "uiTickets": ["T-1", "T-2"],
    "videos": [{
      "ticketIds": ["T-1", "T-2"],
      "path": ".local-runtime/issue-delivery-orchestrator/<run-id>/validation/demo/solution.webm",
      "delivered": "/<worktree absoluto>/.context/demos/<ISSUE>-solucion.mp4"
    }]
  }
}
```

`uiTickets` contiene todos los tickets revisables por UI, incluidas reparaciones. El agente decide
esa clasificación desde el spec y el alcance implementado; el motor comprueba que todos los IDs
declarados estén cubiertos. `path` es obligatorio, dentro del directorio del run. `delivered` también: la ruta absoluta de la
copia en `<worktree>/.context/demos/`, que el motor comprueba y que se entrega al usuario. `url` es
opcional y sólo admite HTTP(S); no reemplaza a `delivered`. No hay formato ni tamaño de video fijos.

Sin tickets revisables por UI: `status: "SKIPPED"`, `uiTickets: []`, `videos: []` y `reason`.
Si falla: `status: "FAILED"`, conservar los `uiTickets`, usar `videos: []` y explicar `reason`.
Ambos resultados mantienen `verifiedCommit` y `runtimeId`.

Tras una reparación o un reset, grabar de nuevo sobre el SHA/runtime finales. Al restaurar los
servicios sin cambiar SHA ni runtime, se puede reutilizar la demo si el archivo y su enlace siguen
disponibles. El resultado queda en `final-runtime-handoff.json` y en el estado del run.
