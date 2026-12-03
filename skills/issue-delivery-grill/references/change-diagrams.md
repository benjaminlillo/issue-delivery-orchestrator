# Diagramas de cambio

Sirven para que el usuario entienda el cambio de un vistazo, antes de leer el resto del spec. Van en
la sección `## Change Diagrams`, en Mermaid, que Linear dibuja a partir de bloques ```` ```mermaid ````.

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

1. **Actual, con los cambios marcados.** El estado de hoy, verificado en el código, con marcas sobre
   lo que cambia:
   - Sufijo `· cambia` y clase `cambia`: el elemento existe y se modifica.
   - Sufijo `· sale` y clase `sale`: el elemento existe y se elimina.
   - Sufijo `· nuevo` y clase `entra`, con borde y flecha punteados: lo que se agrega, conectado al
     punto donde se engancha.

   Usar esas palabras y no símbolos como ✎ o ✕: algunos visores no tienen la fuente y los muestran
   como cuadros vacíos.
2. **Nuevo.** El estado final, sin marcas, para leerlo tal como quedará. Los elementos nuevos
   conservan la clase `entra` para reconocerlos.

## Estilo

- Mostrar sólo lo que cambia y sus vecinos directos. Nada de mapas completos de la app.
- Máximo 12 nodos por diagrama. Si no alcanza, partir en dos diagramas por área.
- Orden de profundidad: de arriba hacia abajo (`TB`) del punto de entrada a los datos, por ejemplo
  pantalla → app → módulo → servicio → repositorio → base. En arquitectura, de izquierda a derecha
  (`LR`) en el sentido del tráfico: usuario → borde → servicio → datos y terceros.
- Agrupar con `subgraph` por app, servicio o cuenta, con id corto y título entre comillas
  (`subgraph api["shops-backend"]`). No anidar más de dos niveles.
- Una flecha entre grupos va de grupo a grupo (`app -->|"POST /quotes"| api`), no entre nodos de
  grupos distintos: así no atraviesa el título del grupo. Rotularla con la llamada o el canal.
- Flechas en un solo sentido, sin cruces. Si dos flechas se cruzan, reordenar los nodos.
- Etiquetas cortas con el nombre real del código o del recurso. Rótulo en las flechas sólo si
  aporta (por ejemplo `HTTP`, `cola`, `FK`).
- No usar otros colores, íconos ni estilos que las tres clases de marca.

Definir las clases así en cada `flowchart`:

```text
classDef cambia fill:#fff4d6,stroke:#d4a017,color:#000
classDef sale fill:#fde2e2,stroke:#c0392b,color:#000,stroke-dasharray:4 3
classDef entra fill:#e3f6e8,stroke:#2e8b57,color:#000,stroke-dasharray:4 3
```

En `erDiagram` no hay clases de nodo confiables en Linear. Marcar con el comentario de cada
atributo (`"cambia: pasa a nullable"`, `"nuevo"`, `"sale"`), y una entidad nueva con un primer
atributo `string marca "entidad nueva"`.

## Ejemplo de componentes

````md
### Componentes

Actual, con los cambios marcados:

```mermaid
flowchart TB
  classDef cambia fill:#fff4d6,stroke:#d4a017,color:#000
  classDef sale fill:#fde2e2,stroke:#c0392b,color:#000,stroke-dasharray:4 3
  classDef entra fill:#e3f6e8,stroke:#2e8b57,color:#000,stroke-dasharray:4 3
  subgraph app["shops-app"]
    P["Pantalla de cotización · cambia"]:::cambia
  end
  subgraph api["shops-backend"]
    C["QuotesController · cambia"]:::cambia --> S[QuotesService]
    S --> R[QuotesRepository]
    N["QuoteNotifier · nuevo"]:::entra
  end
  app -->|"POST /quotes"| api
  S -.-> N
```

Nuevo:

```mermaid
flowchart TB
  classDef entra fill:#e3f6e8,stroke:#2e8b57,color:#000,stroke-dasharray:4 3
  subgraph app["shops-app"]
    P[Pantalla de cotización]
  end
  subgraph api["shops-backend"]
    C[QuotesController] --> S[QuotesService]
    S --> R[QuotesRepository]
    S --> N[QuoteNotifier]:::entra
  end
  app -->|"POST /quotes"| api
```
````

## Ejemplo de entidad relación

````md
```mermaid
erDiagram
  WORK_ORDER ||--o{ QUOTE : tiene
  QUOTE ||--o{ QUOTE_NOTIFICATION : genera
  QUOTE {
    uuid id
    string status "cambia: suma estado sent"
  }
  QUOTE_NOTIFICATION {
    string marca "entidad nueva"
    uuid id
    uuid quote_id "nuevo: FK a QUOTE"
  }
```
````

## Validar antes de presentar

Cada diagrama debe dibujarse sin errores. Guardarlo en un archivo temporal fuera del repositorio y
renderizarlo:

```bash
npx -y @mermaid-js/mermaid-cli -i <diagrama>.mmd -o <diagrama>.png
```

Mirar el PNG y corregir solapamientos, cruces o etiquetas cortadas. Si `npx` no tiene red, revisar
la sintaxis contra los ejemplos de este archivo y decirlo al presentar el spec.
