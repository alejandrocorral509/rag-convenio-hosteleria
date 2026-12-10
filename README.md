# RAG sobre el convenio de hostelería de Cádiz

Asistente que responde dudas laborales sobre el **Convenio Colectivo provincial de Hostelería de Cádiz 2025–2028** citando el artículo de donde sale cada respuesta. Si el convenio no regula algo, lo dice en vez de inventárselo.

Lo hice porque trabajo de camarero los fines de semana y estas dudas (¿me pagan más por la noche?, ¿cuántos días me dan si me caso?, ¿cuánto preaviso tengo que dar?) salen constantemente en el bar.

**Pruébalo:** https://rag-convenio-hosteleria.onrender.com

> La primera pregunta puede tardar hasta un minuto: el servidor gratuito se duerme si nadie lo usa.

## Resultados

Lo evalué con **30 preguntas escritas por mí**, tal y como las haría un compañero del bar (sin copiar las palabras del convenio), cada una con su respuesta correcta y su artículo. Un segundo Claude hace de juez y compara cada respuesta con la correcta.

| Modo | Aciertos | ¿Llegó el artículo necesario? |
|---|---|---|
| Claude sin RAG (solo lo que sabe) | 6/30 (**20 %**) | — |
| RAG | 28/30 (**93 %**) | 97 % |
| RAG + reescritura de la consulta | 29/30 (**97 %**) | 98 % |

| Tipo de pregunta | Sin RAG | RAG | RAG + reescritura |
|---|---|---|---|
| directa (10) | 1 | 10 | 10 |
| sinónimo (6) | 0 | 6 | 6 |
| cifra (4) | 0 | 3 | 3 |
| sin respuesta (6) | 4 | 6 | 6 |
| ambigua (4) | 1 | 3 | 4 |

Sin el convenio, Claude responde con la ley general (15 días por boda en vez de 18, o 15 días de preaviso en vez de 4). Es una sola ejecución de 30 preguntas: sirve para comparar, no es una cifra exacta. Los detalles de cada respuesta están en [`evaluacion/resultados/`](evaluacion/resultados/).

| Tipo de pregunta | Qué pone a prueba |
|---|---|
| directa | Preguntas con palabras parecidas a las del convenio |
| sinónimo | Lo mismo con otras palabras ("me caso" → matrimonio) |
| cifra | Importes que salen de las tablas salariales |
| sin respuesta | Cosas que el convenio no regula (propinas, asuntos propios…): debe reconocerlo |
| ambigua | Preguntas con varias interpretaciones |

## Cómo funciona

```
Pregunta del usuario
   │
   ├─ 1. Claude la reescribe con el vocabulario del convenio ("me caso" → "licencia por matrimonio")
   ├─ 2. Voyage AI convierte pregunta + reescritura en un vector
   ├─ 3. Chroma devuelve los 5 trozos del convenio más parecidos
   ├─ 4. Se añade siempre la tabla salarial del año en curso y el Anexo II (grupos profesionales)
   └─ 5. Claude responde SOLO con esos trozos, cita el artículo y se transmite en streaming
```

**Preparación de los datos** (una sola vez, `preparar/preparar_datos.py`):
1. Extraigo el texto del PDF del BOP. El PDF es un boletín entero, así que recorto solo el convenio y quito las cabeceras de página (un 30 % del texto era "basura").
2. Lo divido en **un trozo por artículo**, más cortes en anexos y en cada tabla salarial anual. Los artículos largos se parten en trozos de 1.500 caracteres con 200 de solape. Resultado: 114 trozos.
3. Calculo el vector de cada trozo con Voyage AI y lo guardo en `datos/`. En el servidor no se recalcula nada: se cargan en Chroma al arrancar.

## Problemas que encontré y cómo los resolví

**La búsqueda fallaba con sinónimos.** Al preguntar "¿cuántos días me dan si me caso?" no aparecía el artículo correcto, porque el convenio dice "matrimonio". Claude no se inventaba nada, pero no le llegaba el trozo bueno. Solución: **reescribir la consulta** con Claude antes de buscar.

**Las cifras de los artículos están desactualizadas.** Los artículos traen los importes de 2025 (por ejemplo, el plus de transporte: 2,89 €) y las tablas del Anexo III los actualizan cada año (3,02 € en 2026). La búsqueda no relaciona un artículo con su tabla, así que Claude daba la cifra antigua. Solución: **trocear cada tabla por año** y pasar **siempre** como contexto fijo la tabla del año en curso y el Anexo II (en qué grupo está cada puesto). Las preguntas de cifras pasaron de 0/4 a 3/4.

**El juez también se equivoca.** Al revisar los fallos uno a uno vi que algunos no eran del RAG: eran respuestas de referencia mías incompletas (por ejemplo, el Art. 22 da 2 días de descanso semanal en centros de más de 20 trabajadores y yo no lo había puesto). Las corregí solo cuando el propio convenio lo justificaba.

**Desplegar sin Ollama.** Empecé calculando los embeddings en local con Ollama (`nomic-embed-text`), pero el servidor gratuito no tiene memoria para un modelo. Cambié a la API de **Voyage AI** (multilingüe), recalculé los vectores y repetí la evaluación para comprobar que no empeoraba. De hecho mejoró con los sinónimos: con `nomic-embed-text` la búsqueda normal acertaba 3 de 6 y necesitaba la reescritura; con Voyage acierta 6 de 6 sin ella.

## Limitaciones

- **No hace cálculos:** a "¿cuánto cobra un camarero a la hora?" da el sueldo mensual, pero no lo convierte a precio por hora.
- **Cada pregunta es independiente:** no recuerda la conversación.
- **Límite de uso de la demo:** 15 preguntas por visitante y día (y 3 por minuto), y la API de embeddings sin tarjeta permite 3 búsquedas por minuto entre todos los visitantes.
- Es **orientativo**: no sustituye al convenio oficial ni a un sindicato o asesor laboral.

## Ejecutarlo en local

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
copy .env.example .env    # y pon tus claves de Anthropic y Voyage AI
uvicorn app.main:app --port 8002
```

Abre http://localhost:8002.

Para repetir la evaluación: `python -m evaluacion.evaluar reescritura` (también `rag` y `sin_rag`).

## Estructura

```
app/rag.py                 El RAG: reescritura, búsqueda, contexto fijo y respuesta
app/main.py                Servidor FastAPI: chat, streaming y límites de uso
web/index.html             Chat web
datos/                     PDF del convenio, trozos y vectores
preparar/preparar_datos.py PDF → trozos → vectores
evaluacion/                30 preguntas, evaluador con LLM como juez y resultados
```

## Tecnologías

Python · FastAPI · API de Claude (Haiku) · Voyage AI (embeddings) · Chroma · pypdf · Render

## Fuente

Convenio Colectivo provincial de Hostelería de Cádiz 2025–2028, publicado en el **BOP de Cádiz n.º 153, de 12 de agosto de 2025** (código de convenio 11000065011981).
