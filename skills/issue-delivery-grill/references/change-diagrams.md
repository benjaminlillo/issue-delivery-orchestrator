# Diagramas de cambio

Sirven para que el usuario entienda el cambio de un vistazo, antes de leer el resto del spec. Van en
la sección `## Change Diagrams` como imágenes con un estilo fijo y una leyenda de colores. Se
escriben en Mermaid, se dibujan con `scripts/render-diagram.mjs` y se suben a Linear. El código
Mermaid queda en el spec, plegado, para poder editarlo.

## Qué diagramas

| Si el cambio... | Diagrama | Tipo Mermaid |
| --- | --- | --- |
| toca código | Componentes: apps, módulos, servicios, controladores, repositorios, pantallas | `flowchart TB` |
| agrega piezas o cambia infraestructura, a cualquier nivel (servicio nuevo, cola, bucket, integración externa, cron, red, ambiente) | Arquitectura | `flowchart LR` |
| cambia modelos de la base (tablas, columnas, relaciones, índices relevantes) | Entidad relación | `erDiagram` |

Incluir todos los que apliquen, en ese orden, cada uno en su subsección `### Componentes`,
`### Arquitectura` o `### Entidad relación`. Si nada aplica, por ejemplo un cambio sólo de copy,
escribir `None` bajo la sección.

## Dos diagramas por tipo

1. **Actual con cambios.** El estado de hoy, verificado en el código, con cada elemento coloreado
   según lo que le pasa: `cambia` (se modifica), `sale` (se elimina) o `entra` (se agrega,
   conectado con flecha punteada al punto donde se engancha). Lo que no cambia usa `base`.
2. **Nuevo.** El estado final. Lo agregado conserva `entra` para reconocerlo y lo eliminado ya no
   aparece.

La leyenda la agrega el script: no dibujarla dentro del diagrama ni repetir la marca en el texto de
los nodos. Lo nuevo y lo que sale también llevan borde punteado, para que se distingan sin depender
del color.

## Estilo

- Mostrar sólo lo que cambia y sus vecinos directos. Nada de mapas completos de la app.
- Máximo 12 nodos por diagrama. Si no alcanza, partir en dos diagramas por área.
- Orden de profundidad: de arriba hacia abajo (`TB`) del punto de entrada a los datos, por ejemplo
  pantalla → app → módulo → servicio → repositorio → base. En arquitectura, de izquierda a derecha
  (`LR`) en el sentido del tráfico: usuario → borde → servicio → datos y terceros.
- Nodos redondeados: `A("Nombre")`. Bases de datos con `A[("Nombre")]`.
- Agrupar con `subgraph` por app, servicio o cuenta, con id corto y título entre comillas
  (`subgraph api["shops-backend"]`). No anidar más de dos niveles.
- Una flecha entre grupos va de grupo a grupo (`app -->|"POST /quotes"| api`), no entre nodos de
  grupos distintos: así no atraviesa el título del grupo. Rotularla con la llamada o el canal.
- Flechas en un solo sentido, sin cruces. Si dos flechas se cruzan, reordenar los nodos.
- Etiquetas cortas con el nombre real del código o del recurso.
- No usar otros colores, íconos ni estilos que las cuatro clases de abajo. El tema, la fuente y el
  espaciado los fija `scripts/mermaid-config.json`; no agregar bloques `%%{init}%%`.

Empezar cada diagrama con estas clases y asignar una a cada nodo con `:::clase`:

```text
classDef base fill:#ffffff,stroke:#cbd5e1,stroke-width:1px,color:#0f172a
classDef cambia fill:#fef3c7,stroke:#d97706,stroke-width:2px,color:#78350f
classDef entra fill:#dcfce7,stroke:#16a34a,stroke-width:2px,color:#14532d,stroke-dasharray:5 4
classDef sale fill:#fee2e2,stroke:#dc2626,stroke-width:2px,color:#7f1d1d,stroke-dasharray:5 4
```

En `erDiagram`, las clases van al final y se asignan en la entidad (`QUOTE:::cambia { ... }`). El
comentario del atributo dice qué cambia en él (`"cambia: pasa a nullable"`, `"nuevo"`, `"sale"`).

## Ejemplos

Componentes, actual con cambios:

```mermaid
flowchart TB
  classDef base fill:#ffffff,stroke:#cbd5e1,stroke-width:1px,color:#0f172a
  classDef cambia fill:#fef3c7,stroke:#d97706,stroke-width:2px,color:#78350f
  classDef entra fill:#dcfce7,stroke:#16a34a,stroke-width:2px,color:#14532d,stroke-dasharray:5 4
  classDef sale fill:#fee2e2,stroke:#dc2626,stroke-width:2px,color:#7f1d1d,stroke-dasharray:5 4
  subgraph app["shops-app"]
    P("Pantalla de cotización"):::cambia
  end
  subgraph api["shops-backend"]
    C("QuotesController"):::cambia --> S("QuotesService"):::base
    S --> R("QuotesRepository"):::base
    S -.-> N("QuoteNotifier"):::entra
    S --> L("LegacyMailer"):::sale
  end
  app -->|"POST /quotes"| api
```

Arquitectura, actual con cambios:

```mermaid
flowchart LR
  classDef base fill:#ffffff,stroke:#cbd5e1,stroke-width:1px,color:#0f172a
  classDef cambia fill:#fef3c7,stroke:#d97706,stroke-width:2px,color:#78350f
  classDef entra fill:#dcfce7,stroke:#16a34a,stroke-width:2px,color:#14532d,stroke-dasharray:5 4
  classDef sale fill:#fee2e2,stroke:#dc2626,stroke-width:2px,color:#7f1d1d,stroke-dasharray:5 4
  U("Taller"):::base -->|HTTPS| CF("Cloudflare"):::base
  subgraph prd["AWS producción"]
    ALB("prd-alb"):::base --> SA("ECS shops-app"):::base
    SA -->|"Service Connect"| SB("ECS shops-backend"):::cambia
    SB --> DB[("RDS prd-db · shops")]:::base
    SB -.-> Q("SQS quote-notifications"):::entra
    Q -.-> W("ECS shops-notifier"):::entra
  end
  CF --> ALB
  W -.-> SES("SES"):::entra
```

Entidad relación, actual con cambios:

```mermaid
erDiagram
  WORK_ORDER ||--o{ QUOTE : tiene
  QUOTE ||--o{ QUOTE_NOTIFICATION : genera
  QUOTE_LEGACY_LOG }o--|| QUOTE : registra
  WORK_ORDER:::base {
    uuid id
  }
  QUOTE:::cambia {
    uuid id
    string status "cambia: suma estado sent"
  }
  QUOTE_NOTIFICATION:::entra {
    uuid id
    uuid quote_id "FK a QUOTE"
  }
  QUOTE_LEGACY_LOG:::sale {
    uuid id
  }
  classDef base fill:#ffffff,stroke:#cbd5e1,color:#0f172a
  classDef cambia fill:#fef3c7,stroke:#d97706,stroke-width:2px,color:#78350f
  classDef entra fill:#dcfce7,stroke:#16a34a,stroke-width:2px,stroke-dasharray:5 4,color:#14532d
  classDef sale fill:#fee2e2,stroke:#dc2626,stroke-width:2px,stroke-dasharray:5 4,color:#7f1d1d
```

## Dibujar, revisar y publicar

1. Guardar cada diagrama como `.mmd` en un directorio ignorado: el del run, o fuera del repositorio
   si no hay run.
2. Dibujarlo:

   ```bash
   node <grill>/scripts/render-diagram.mjs <diagrama>.mmd <diagrama>.png --title "Componentes · actual con cambios"
   ```

   Usa `npx @mermaid-js/mermaid-cli@12` con `mermaid-config.json` y Chrome (`google-chrome`, o
   `CHROME_BIN`). Agrega el título y la leyenda.
3. Mirar el PNG. Corregir solapamientos, cruces, etiquetas cortadas o nodos de más, y volver a
   dibujar.
4. Subirlo con `codex-linear file upload <diagrama>.png` y usar el `assetUrl` que devuelve.
5. En el spec, por cada diagrama:

   ````md
   ### Componentes

   ![Componentes · actual con cambios](<assetUrl>)

   ![Componentes · nuevo](<assetUrl>)

   +++ Fuente Mermaid

   ```mermaid
   <código del diagrama actual>
   ```

   ```mermaid
   <código del diagrama nuevo>
   ```

   +++
   ````

Si no se puede dibujar (sin red para `npx` o sin Chrome), dejar sólo los bloques Mermaid sin plegar,
que Linear dibuja con su propio estilo, y decirlo al presentar el spec. Un cambio en un diagrama
obliga a dibujarlo y subirlo de nuevo.
