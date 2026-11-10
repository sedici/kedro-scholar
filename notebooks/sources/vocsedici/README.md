# VOC Sedici

Guía de uso para la ingesta de `voc.sedici` desde una restauración local del
dump de Drupal/MariaDB.

## Flujo

1. Levantar una instancia MariaDB local y restaurar el dump de VOC SEDICI.
2. Probar `vocsedici_extract.ipynb` y ejecutar `vocsedici_extract` para copiar tablas Drupal relevantes a parquet.
3. Probar `vocsedici_load.ipynb` y ejecutar `vocsedici_load` para cargar esas mismas tablas en landing.
4. Modelar después en dbt sobre `ldg_vocsedici`.

## MariaDB local

La extracción espera una base MariaDB accesible mediante las credenciales
locales `voc_mariadb`. La configuración de desarrollo actual utiliza el puerto
`3307` y la base `voc_sedici`.

`dw-scholar` no define actualmente el servicio MariaDB ni la restauración del
dump. Por lo tanto, esos pasos deben resolverse antes de volver a ejecutar
`vocsedici_extract`. Los dumps, credenciales y datos restaurados no se
versionan.

## Pipelines Kedro

`vocsedici_extract`:
- lee las tablas completas desde la restauración MariaDB local;
- copia las tablas Drupal relevantes a `raw/voc/*.parquet`;
- registra procedencia y fecha de extracción;
- no limita filas por utilizar `env=dev`.

`vocsedici_load`:
- lee los parquet producidos por `vocsedici_extract`;
- reemplaza el contenido de cada tabla correspondiente en `ldg_vocsedici`;
- agrega la fecha de carga.


## Tablas actuales

- `node`
- `node_field_data`
- `paragraphs_item`
- `paragraphs_item_field_data`
- `paragraph__field_persona_id`
- `paragraph__field_institucion`
- `paragraph__field_fecha_inicio`
- `paragraph__field_fecha_fin`
- `node__field_nombre`
- `node__field_apellido`
- `node__field_orcid`
- `node__field_mail`
- `node__field_dni`
- `node__field_cuit`
- `node__field_telefono`
- `node__field_direcci_n`
- `node__field_google_scholar`
- `node__field_researchgate`
- `node__field_old_id`
- `node__field_filiacion`
- `node__field_nombre_institucion`
- `node__field_nombre_institucion_variant`
- `node__field_abreviatura`
- `node__field_id_pidu`
- `node__field_id_termino`
- `node__field_padre`

## Criterio

Extract y landing conservan tablas crudas con metadata de proceso:
- `_extract_datetime`
- `_extract_date`
- `_filter_param`
- `_filter_value`
- `_source_table`
- `_load_datetime`

Los joins para `persona`, `institución` y demás modelos quedan para dbt.

En particular, la relación persona-institución puede modelarse desde `paragraphs`:
- `paragraphs_item_field_data.parent_id` referencia el `nid` del nodo persona
- `paragraph__field_institucion.field_institucion_target_id` referencia el `nid` del nodo institucion
- `paragraph__field_fecha_inicio` y `paragraph__field_fecha_fin` permiten modelar vigencia
