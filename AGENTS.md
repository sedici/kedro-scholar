# Convenciones de kedro-scholar

## Responsabilidad

- Kedro se ocupa de extraer datos, conservar artefactos raw y cargarlos en las
  bases relacionales que luego transforma dbt.
- Mantener los nodos sencillos y hacer explícitas sus entradas y salidas en el
  grafo del pipeline.
- Resolver las lecturas y escrituras mediante el catálogo, sin incorporar
  credenciales ni conexiones particulares en notebooks o nodos.

## Código y documentación

- Escribir en inglés los identificadores, mensajes de error, comentarios de
  código y docstrings.
- Escribir en español la documentación narrativa en Markdown, salvo que el
  público definido para un documento requiera otro idioma.
- En los comentarios que presentan una función, usar como máximo cuatro líneas
  y asignar un propósito claro a cada línea.
- No cortar una idea solamente para ajustar el ancho de línea. Reformularla si
  fuera necesario para conservar a la vez la unidad semántica y el formato.

## Desarrollo de pipelines

- Usar la notebook de una fuente para comprender y probar el flujo antes de
  trasladarlo a `nodes.py` y `pipeline.py`.
- Mantener una instancia de nodo por responsabilidad concreta y reutilizarla
  mediante namespaces cuando varias entidades siguen el mismo flujo.
- Tratar las listas de entidades que forman el grafo como parte del contrato
  del pipeline, no como parámetros operativos de una ejecución.
- Probar la topología del pipeline además del comportamiento aislado de sus
  nodos.

## Validación y versionado

- Validar formato, pruebas específicas y estructura de las notebooks antes de
  versionar un pipeline.
- No incluir datos, dumps, credenciales, outputs locales ni archivos generados.
- Separar cambios de catálogo, implementación y documentación cuando puedan
  revisarse de manera independiente.
