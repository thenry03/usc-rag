# CLAUDE.md — usc-rag

Complementa el `~/.claude/CLAUDE.md` general: aquí solo va lo propio de este proyecto.

Prototipo del TFG de Enrique (Grao en Enxeñaría Informática, USC): sistema de pregunta-respuesta
(RAG) sobre la normativa oficial de la USC con modelos de lenguaje locales. El núcleo del TFG es
**evaluar** combinaciones de recuperador + modelo de generación; la demo es secundaria.

El estado actual del trabajo no se describe aquí: consúltalo en `git log`, las ramas `phase-*` y
las etiquetas `phase-N`. Si no está claro en qué punto estamos, pregunta antes de empezar.

## Cómo trabajar en este proyecto

Estas reglas son más estrictas que las generales y, en este proyecto, mandan sobre ellas.

- Pide confirmación antes de crear o modificar archivos y antes de ejecutar cualquier comando que
  cambie algo (`uv add`, regenerar datos...). Leer y ejecutar los tests o el linter no necesita
  permiso.
- Una fase cada vez: no empieces la siguiente hasta que yo confirme que la anterior funciona.
- Trabaja en piezas pequeñas que pueda revisar, no archivos enteros de golpe.
- Todo código que no haya escrito yo debe venir explicado bloque a bloque (qué hace y por qué), no
  solo en 2-3 líneas. Con especial detalle en expresiones regulares, librerías nuevas y patrones
  no evidentes. Tengo que poder defender cada línea ante un tribunal.
- Sobre la normativa, el corpus o los resultados: si algo no está en las fuentes, dilo. No
  inventes datos, artículos ni resultados.
- **La memoria del TFG la escribo yo entera.** No redactes ni reformules texto para la memoria.
  Sí puedes proponer estructura ("aquí explica A y B"), explicar conceptos y comentar mis
  borradores sin reescribirlos.
- Al cerrar una fase, dame una lista de comprobación: tests que deben pasar, comprobaciones
  manuales sobre los datos reales, linter y formato, casos límite, commit y etiqueta.
- Al terminar una sesión, dame un resumen breve para la bitácora: qué se hizo, qué se decidió y
  por qué, y qué queda pendiente.

## Comandos

Todo se ejecuta con `uv` (Python 3.13). Nunca uses `pip` directamente.

```bash
uv sync                                       # instalar el entorno desde uv.lock
uv run pytest -m "not slow and not ollama"    # tests rápidos (los mismos que la CI)
uv run pytest                                 # todos, incluidos los que necesitan GPU u Ollama
uv run ruff check .
uv run ruff format --check .
uv add <paquete>                              # nueva dependencia
```

Marcadores de pytest: `slow` (lentos o con GPU) y `ollama` (necesitan los modelos en local).
La CI (`.github/workflows/ci.yml`) ejecuta `uv sync --locked`, ruff y los tests rápidos en cada
push a `main` y en cada pull request: antes de dar algo por terminado, eso tiene que pasar.

La configuración de ruff, pytest y las dependencias está en @pyproject.toml: no la dupliques aquí.

## Estructura

- `src/usc_rag/`: el paquete, con un módulo por etapa del pipeline; las rutas, en `config.py`.
- `tests/`: tests de pytest, incluidos los de integridad de los datos.
- `data/`: `sources.csv` (catálogo del corpus), `questions.csv` (banco de preguntas),
  `current/` (normas vigentes), `scanned/`, `excluded/`.
- `data/processed/` y `data/index/`: salidas generadas, ignoradas por git. Se regeneran, no se
  editan a mano.
- `private/`: material que **nunca** se sube al repositorio.

## Datos

- Fuente prioritaria: el DOG. Si existe texto consolidado (p. ej. en lex.gal), se usa ese,
  filtrando solo lo vigente. Otras fuentes, solo cuando no hay alternativa.
- Los CSV se guardan con finales de línea LF. LibreOffice reintroduce CRLF al guardar; hay un
  test que lo detecta.
- Cualquier cambio en `sources.csv` o en los documentos debe mantener en verde
  `tests/test_data_integrity.py`.

## Modelos y reproducibilidad

- Generación local con Ollama. Modelo de referencia: la familia Qwen; el mismo modelo de
  principio a fin, para poder atribuir las mejoras al sistema y no al cambio de modelo.
- Configuración de referencia en las pruebas: temperatura 0, semilla 42, sin razonamiento.
- Los experimentos comparan más modelos y recuperadores (léxicos y neuronales), pero cambiar la
  configuración de referencia es una decisión explícita mía, no un ajuste de paso.
- Los modelos grandes se ejecutan en el clúster del CiTIUS. Sus credenciales y datos de acceso no
  van en el repositorio ni en este archivo.

## Estilo de código

- En los tests: las constantes que usa un solo test, junto a ese test; las compartidas, arriba.

## Git

- Tipos de commit propios de este proyecto: `data` (cambios en los datos) y `eval` (evaluación y
  experimentos).
- Una rama por fase (`phase-N-<nombre>`), pull request a `main` con merge commit y etiqueta
  `phase-N` al cerrarla. No fusiones ni etiquetes sin que te lo pida.
