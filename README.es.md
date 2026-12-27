[English](README.md) · [简体中文](README.zh-CN.md) · [日本語](README.ja.md) · [Español](README.es.md)

# Herramientas para revisar la estructura de una letra

¿Qué cambió en el último estribillo? ¿Se puede cantar la segunda estrofa con el mismo ritmo que la primera? Esta herramienta de Songbounce compara secciones y localiza los versos añadidos, eliminados o desplazados. También permite estimar sílabas y analizar rimas finales en inglés.

**Para letras en español, usa `--structure-only`.** Conserva el análisis de la estructura y las repeticiones y desactiva los cálculos de palabras y sílabas del inglés. El programa no calcula la métrica española ni las sinalefas.

[Descargar el ZIP con ejemplos](https://github.com/ai-song-generator/lyric-structure-tools/archive/refs/heads/main.zip) · [Ver un informe](docs/lanterns.md) · [Reglas y etiquetas](RULES.md) · [Evaluación en inglés](BENCHMARKS.md)

![Esquema de rima y versos eliminados, desplazados y modificados en el estribillo de Lanterns](assets/demo.gif)

[De la idea musical a la letra completa (en inglés)](docs/prompt-to-lyrics.md) · Corrige dos secciones vacías de «Last Bus In» y descubre qué verso se convierte en respuesta en el último estribillo.

## Compara dos estribillos

Descomprime el ZIP y abre la carpeta que contiene `lyric_check.py`. Basta con Python 3.8 o posterior y su biblioteca estándar. La revisión se ejecuta sin conexión, cuenta ni clave de API.

Copia el bloque completo en Bash o zsh. El guion `-` en lugar del nombre de archivo indica que el programa debe leer texto UTF-8 de la entrada estándar.

```sh
python3 lyric_check.py - --structure-only --strict <<'EOF_LYRICS'
[Estrofa]
El tranvía dobla la esquina

[Estribillo]
Deja una luz en la ventana
Ya casi llego

[Estribillo 2]
Deja una luz en la ventana.
Ya estoy en casa
EOF_LYRICS
```

El informe muestra 3 secciones y 5 versos. El segundo estribillo se clasifica como `variation`. Las líneas se numeran desde 1, incluidas las etiquetas y las líneas en blanco.

| Primer estribillo | Segundo estribillo | Resultado |
| --- | --- | --- |
| Línea 5 | Línea 9 | `unchanged`. El punto final no afecta a la coincidencia. |
| Línea 6 | Línea 10 | `modified`. La voz pasa de anunciar su llegada a estar en casa. |

Prueba a sustituir las líneas 9 y 10 por las líneas 6 y 5, en ese orden. El resultado será `reordered`. Cada verso anterior solo puede emparejarse una vez. Si una frase aparece una sola vez en el primer estribillo y dos veces en el segundo, la segunda aparición cuenta como nueva.

Para revisar tu letra, guárdala como texto UTF-8 y sustituye la ruta del ejemplo por la de tu archivo. Así evitas que el texto de una canción inédita quede en el historial de la terminal.

```sh
python3 lyric_check.py examples/lanterns.txt --structure-only
```

## Corrige los avisos de estructura

- Reserva los corchetes para las etiquetas. Escribe cada etiqueta en una línea propia y deja una línea en blanco antes de la siguiente sección. Si escribes `[Estrofa] Primera frase` en una sola línea, el programa la omite y señala su ubicación.
- `[Estribillo]`, `[Coro]`, `[Chorus]` y `[Hook]` necesitan al menos un verso. Un `[Pre-Chorus]` no cuenta como estribillo. Para canciones sin estribillo, añade `--no-chorus`.
- Puedes dejar vacíos `[Instrumental Break]` y `[Guitar Solo]`. Para una introducción sin voz usa `[Instrumental Intro]`. Un `[Intro]` vacío provoca un aviso. La letra completa necesita al menos un verso.

## Explora las rimas y el ritmo en inglés

```sh
python3 lyric_check.py examples/lanterns.txt --cmudict examples/lanterns.dict --rhyme --markdown
python3 lyric_check.py examples/night_train.txt --strict
```

Compara [Lanterns](examples/lanterns.txt) con [su informe](docs/lanterns.md). En la primera estrofa, *rain* rima con *train* y *stone* con *alone*. El esquema es **ABAB**. En el último estribillo, la línea 9 pasa a la 15, desaparece la 10 y se añade la 19.

Para usar `--rhyme`, indica la ruta de un diccionario local de pronunciación con `--cmudict`. El programa compara los sonidos a partir de la última vocal tónica de la palabra final de cada verso. Las letras que identifican los grupos se asignan de nuevo en cada sección. Un `?` indica una terminación sin resolver. El [diccionario de ejemplo](examples/lanterns.dict) solo cubre las palabras finales de esta letra. Para otro texto, [prepara un diccionario local](BENCHMARKS.md#reproduce-the-comparison) u omite ambas opciones para hacer una revisión básica.

En [Night Train](examples/night_train.txt), la línea 4 tiene unas 8 sílabas. La mediana de esa estrofa es de 3 sílabas y la línea 13, que ocupa el mismo lugar en la estrofa siguiente, también tiene 3. Prueba a cantar ambas con el mismo pulso antes de recortar la frase más larga. Ninguna supera el límite predeterminado de 14 sílabas. Las sugerencias de ritmo por sí solas no hacen fallar el modo estricto.

El programa no detecta el idioma ni puede anticipar cómo se cantará la letra. Incluso una frase en español sin tildes puede interpretarse como inglés. Si una línea contiene cifras o letras como *á* o *ñ*, se omite la estimación de toda esa línea. El total de palabras de la sección y de la letra se muestra como `n/a` o `null` en JSON. La opción `--structure-only` es incompatible con `--max-syllables`, `--cmudict` y `--rhyme`.

## Comparte informes y automatiza la revisión

```sh
python3 lyric_check.py examples/slow_spin.txt --markdown --redact
python3 lyric_check.py --strict --json --redact - < examples/sample_lyrics.txt
```

**Añade `--redact` antes de compartir un informe.** La salida habitual puede incluir nombres de secciones, versos que superan el límite y palabras que riman. Esta opción sustituye los nombres por números y omite el texto y las palabras finales. Revisa los datos que siguen visibles, como los números de línea, los tipos de sección, los recuentos, la posición de los cambios y los grupos de rima. La opción no modifica el archivo original ni el historial de la terminal.

En una integración, comprueba la versión de las reglas con `rules_version` y consulta el campo `rule_id` de cada elemento de `findings`. Por ejemplo, `chorus.missing` indica que falta un estribillo con letra y `english.limit` señala que se superó el límite de sílabas.

| Código de salida | Significado |
| --- | --- |
| 0 | Se generó el informe. Con `--strict`, se superaron todas las comprobaciones activas. |
| 1 | El modo estricto detectó un aviso o un verso que supera el límite de sílabas. |
| 2 | Los argumentos no son válidos, la entrada no se puede leer o hay un problema con el diccionario. |

Para instalar el comando `lyric-check`, activa un entorno virtual y ejecuta `python3 -m pip install .`. Puedes comprobar los [casos de prueba](tests/fixtures.json) con `python3 tests/test_examples.py`.

[API de Python y automatización](docs/integrations.md) · [Esquema JSON del informe](docs/report.schema.json) · [Lista de revisión](checklists/pre-generation-checklist.md) · [Plantillas para crear música con IA](https://github.com/ai-song-generator/ai-music-prompt-templates) · [Historial de cambios](CHANGELOG.md) · [Licencia MIT](LICENSE)
