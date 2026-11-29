# Convenciones para notebooks de kedro-scholar

## Alcance

- Estas instrucciones se aplican a todas las notebooks bajo este directorio.
- Las notebooks documentan y exploran flujos reproducibles; no reemplazan los
  pipelines, modelos, pruebas ni contratos mantenidos en código.
- Acceder a los datos mediante el catálogo de Kedro. No incorporar conexiones,
  credenciales ni particularidades de `conf/local/` en las notebooks.

## Organización

- `sources/<fuente>/` explica cómo se extraen y cargan los datos de una fuente.
- `marts/custom/<organización>/` explica la naturaleza, procedencia, utilidad y
  limitaciones de un producto de datos institucional.
- `marts/audit/<organización>/` contiene validaciones técnicas, diagnósticos,
  controles de cobertura y casos límite de esos productos.
- No mezclar en una notebook narrativa todos los controles detallados de su
  notebook de auditoría.

## Notebooks de fuentes

- Distinguir con claridad extracción, artefactos raw, carga y tablas destino.
- Documentar fuente, parámetros relevantes, procedencia y límites de una
  ejecución de desarrollo.
- No ejecutar una cosecha completa ni una carga con efectos sobre PostgreSQL
  salvo pedido explícito y verificación previa del entorno y del alcance.

## Notebooks narrativas de marts

- Escribir para lectores que no necesitan conocer la implementación interna de
  Kedro o dbt.
- Organizar cada sección alrededor de una pregunta, un resultado y una
  interpretación o limitación.
- Explicar como mínimo fecha de corte, fuentes, grano, cobertura e inferencias.
- Preferir tablas compactas y visualizaciones legibles. Dejar matrices extensas,
  previews técnicos y casos problemáticos en la notebook de auditoría.
- No presentar señales calculadas como hechos validados; conservar advertencias
  sobre candidatos, matches e inferencias.

## Notebooks de auditoría

- Conservar aserciones, conteos de control, categorías no resueltas, extremos y
  ejemplos necesarios para evaluar la calidad del producto.
- Distinguir invariantes generales de métricas esperadas para un snapshot
  fechado, como las usadas para reproducir resultados de una tesis.
- Hacer explícitos los valores faltantes y evitar filtros o imputaciones
  silenciosas.
- Una validación exploratoria importante y estable debe promoverse a una prueba
  automatizada en Kedro o dbt cuando corresponda.

## Ejecución y efectos

- Un pedido de revisión o edición no autoriza a ejecutar la notebook.
- No sobrescribir outputs, limpiar todas las salidas ni cambiar el kernel salvo
  que sea necesario para la tarea o haya sido solicitado.
- Conservar outputs y contadores de ejecución cuando documenten una validación
  reproducible. Antes de versionarlos, comprobar que no incluyan errores,
  secretos, datos sensibles ni resultados desproporcionados.
- Antes de ejecutar, confirmar que el kernel y el catálogo apuntan al entorno
  previsto y distinguir lecturas de operaciones con efectos externos.
- No agregar exportaciones CSV, Parquet u otros artefactos sin una decisión
  explícita sobre contrato, formato, destino y versionado.
- No versionar datos generados, credenciales, dumps ni configuración local.

## Cambios y revisión

- Preservar celdas y cambios no relacionados del usuario.
- Evitar diffs masivos producidos solamente por metadatos o outputs cuando se
  modifica contenido fuente.
- Al revisar una notebook, evaluar por separado corrección del código, calidad
  de los datos, claridad narrativa y adecuación de las salidas al público.
- Validar la estructura JSON de la notebook y ejecutar `git diff --check` antes
  de dar por terminado un cambio.
