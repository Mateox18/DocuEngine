# data/

Datos locales del proyecto. Git ignora todo lo que hay aquí salvo este archivo:
el corpus y las consultas pueden contener documentos privados, y las salidas se
regeneran corriendo los scripts.

```text
data/
├── corpus/            documentos de entrada (lo que se indexa)
├── consultas.jsonl    preguntas; con la clave "esperado" sirven para evaluar
└── salidas/           lo que genera el pipeline; se puede borrar sin perder nada
    ├── base_vectorial/
    ├── resultados.jsonl
    ├── errores_parseo.jsonl
    └── errores_indexacion.jsonl
```

Los valores por defecto de `scripts/main.py`, `scripts/generador.py` y
`scripts/evaluar.py` apuntan a estas rutas.
