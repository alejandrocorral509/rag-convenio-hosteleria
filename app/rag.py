"""RAG sobre el Convenio Colectivo de Hostelería de Cádiz 2025-2028.

Flujo de una pregunta:
1. Claude reescribe la pregunta con el vocabulario del convenio (query rewriting).
2. Voyage AI convierte pregunta + reescritura en un vector.
3. Chroma devuelve los 5 trozos del convenio más parecidos.
4. Se añade el contexto fijo: la tabla salarial del año en curso y el Anexo II.
5. Claude responde SOLO con esos trozos y cita el artículo.
"""

import json
import time
from datetime import date
from pathlib import Path

import chromadb
import voyageai
from anthropic import Anthropic
from dotenv import load_dotenv

load_dotenv()  # Lee ANTHROPIC_API_KEY y VOYAGE_API_KEY del .env

CARPETA_DATOS = Path(__file__).resolve().parent.parent / "datos"
MODELO_VOYAGE = "voyage-4"
MODELO_CLAUDE = "claude-haiku-5-5"
CUANTOS = 5  # Trozos que devuelve la búsqueda
ANIO = date.today().year  # Decide qué tabla salarial se usa

INSTRUCCIONES = """Respondes dudas sobre el Convenio Colectivo provincial de Hostelería de Cádiz 2025-2028.

Normas:
- Responde SOLO con la información de los fragmentos que te paso. No uses lo que sepas por tu cuenta.
- Cita siempre de qué artículo o anexo sale la respuesta (por ejemplo: "según el Art. 24").
- Si los fragmentos no contienen la respuesta, di "No lo he encontrado en el convenio" y, si hay algo relacionado, menciónalo. No te inventes nada.
- La persona que pregunta no ve los fragmentos: nunca digas "los fragmentos", "me has pasado" ni "si me pasas". Habla del "convenio".
- Si la pregunta es ambigua, explica las posibles interpretaciones.
- Responde en español, breve y claro, como se lo explicarías a un camarero.
- Termina siempre con: "Información orientativa: consulta el convenio oficial o a tu sindicato."
- No copies tablas completas: da solo las cifras que responden a la pregunta.
"""

# Normas que dependen de la fecha (f-string: {ANIO} se cambia por el año en curso)
INSTRUCCIONES += f"""- Hoy es {date.today():%d/%m/%Y}. Las cifras que aparecen dentro de los artículos son las de 2025. Las actualizadas para {ANIO} están en la tabla salarial de {ANIO} del Anexo III, que siempre te paso: usa esas y di que son de {ANIO}.
- Qué categoría (camarero, cocinero...) pertenece a cada grupo profesional lo dice el Anexo II, que también te paso siempre.
"""

# Solo para la evaluación: Claude contestando sin darle el convenio
INSTRUCCIONES_SIN_RAG = """Respondes dudas sobre el Convenio Colectivo provincial de Hostelería de Cádiz 2025-2028.

Normas:
- Responde con lo que sepas. Si no lo sabes, dilo; no te inventes nada.
- Si puedes, di de qué artículo sale la respuesta.
- Responde en español, breve y claro, como se lo explicarías a un camarero.
"""

INSTRUCCIONES_REESCRIBIR = """Reescribe la pregunta de un trabajador de hostelería con las palabras que usaría un convenio colectivo español, para poder buscarla en el convenio.
Devuelve SOLO la consulta reescrita, en una línea, sin explicaciones.

Ejemplo:
Pregunta: ¿Cuánto me pagan por trabajar de noche?
Consulta: nocturnidad, complemento por trabajo nocturno, incremento sobre el salario base"""


class LimiteVoyage(Exception):
    """Voyage rechaza la petición por el límite de uso (sin tarjeta: 3 peticiones por minuto)."""


claude = Anthropic()
voyage = voyageai.Client(max_retries=0)  # Los reintentos los gestiona vector_pregunta()


def crear_coleccion():
    """Carga los trozos y sus vectores (ya calculados) en una colección de Chroma en memoria.
    En el servidor no se recalcula nada: solo se calcula el vector de cada pregunta."""
    with open(CARPETA_DATOS / "trozos.json", encoding="utf-8") as archivo:
        trozos = json.load(archivo)
    with open(CARPETA_DATOS / "vectores-voyage.json", encoding="utf-8") as archivo:
        vectores = json.load(archivo)

    coleccion = chromadb.EphemeralClient().get_or_create_collection(
        name="convenio", configuration={"hnsw": {"space": "cosine"}}
    )
    coleccion.add(
        ids=[str(t["id"]) for t in trozos],
        documents=[t["texto"] for t in trozos],
        metadatas=[{"titulo": t["titulo"]} for t in trozos],
        embeddings=vectores,
    )
    return coleccion


coleccion = crear_coleccion()


def texto_de(respuesta):
    """Junta los bloques de texto de una respuesta de Claude (ignora los de pensamiento)."""
    texto = "".join(bloque.text for bloque in respuesta.content if bloque.type == "text")
    if respuesta.stop_reason == "max_tokens":
        texto += "\n\n⚠️ (Respuesta cortada: se ha alcanzado el límite de tokens)"
    return texto


def vector_pregunta(texto, intentos=5):
    """Vector de la pregunta con el mismo modelo que los trozos. Si salta el límite, espera y reintenta."""
    for intento in range(intentos):
        try:
            return voyage.embed([texto], model=MODELO_VOYAGE, input_type="query").embeddings[0]
        except voyageai.error.RateLimitError:
            if intento < intentos - 1:
                time.sleep(21)  # 60 s / 3 peticiones por minuto, más un segundo de margen
    raise LimiteVoyage()


def reescribir(pregunta):
    respuesta = claude.messages.create(
        model=MODELO_CLAUDE,
        max_tokens=1024,
        system=INSTRUCCIONES_REESCRIBIR,
        messages=[{"role": "user", "content": pregunta}],
    )
    return texto_de(respuesta).strip()


def buscar(pregunta, reescribir_consulta=True, intentos=5):
    texto_busqueda = pregunta
    if reescribir_consulta:
        texto_busqueda = pregunta + "\n" + reescribir(pregunta)  # Original + reescrita

    vector = vector_pregunta(texto_busqueda, intentos)
    resultado = coleccion.query(query_embeddings=[vector], n_results=CUANTOS)
    return list(zip(resultado["metadatas"][0], resultado["documents"][0]))


def fragmentos_fijos():
    """La tabla salarial del año en curso y el Anexo II van siempre: las cifras de los
    artículos son de 2025 y la búsqueda no relaciona un artículo con su tabla."""
    resultado = coleccion.get(
        where={"titulo": {"$in": [f"ANEXO III · TABLA SALARIAL {ANIO}", "ANEXO II"]}}
    )
    return list(zip(resultado["metadatas"], resultado["documents"]))


def preparar_mensaje(pregunta, fragmentos):
    """Añade el contexto fijo y monta el mensaje para Claude, con cada fragmento entre etiquetas."""
    textos_vistos = [texto for _, texto in fragmentos]
    for datos, texto in fragmentos_fijos():
        if texto not in textos_vistos:
            fragmentos.append((datos, texto))

    contexto = ""
    for datos, texto in fragmentos:
        contexto += f'<fragmento titulo="{datos["titulo"]}">\n{texto}\n</fragmento>\n\n'
    return f"Fragmentos del convenio:\n\n{contexto}Pregunta: {pregunta}"


def preguntar(pregunta, modo="reescritura"):
    """Para la evaluación. modo: "sin_rag", "rag" o "reescritura".
    Devuelve (texto de la respuesta, fragmentos usados)."""
    if modo == "sin_rag":
        respuesta = claude.messages.create(
            model=MODELO_CLAUDE,
            max_tokens=2048,
            system=INSTRUCCIONES_SIN_RAG,
            messages=[{"role": "user", "content": pregunta}],
        )
        return texto_de(respuesta), []

    fragmentos = buscar(pregunta, reescribir_consulta=(modo == "reescritura"))
    respuesta = claude.messages.create(
        model=MODELO_CLAUDE,
        max_tokens=2048,
        system=INSTRUCCIONES,
        messages=[{"role": "user", "content": preparar_mensaje(pregunta, fragmentos)}],
    )
    return texto_de(respuesta), fragmentos


def preguntar_en_directo(pregunta):
    """Para la web: devuelve la respuesta a trozos según la escribe Claude (streaming)."""
    try:
        # En la web no hago esperar 5 minutos a nadie: como mucho, un reintento
        fragmentos = buscar(pregunta, intentos=2)
    except LimiteVoyage:
        yield "Ahora mismo hay muchas preguntas a la vez. Espera un minuto y vuelve a intentarlo 🙏"
        return

    with claude.messages.stream(
        model=MODELO_CLAUDE,
        max_tokens=2048,
        system=INSTRUCCIONES,
        messages=[{"role": "user", "content": preparar_mensaje(pregunta, fragmentos)}],
    ) as stream:
        for trozo in stream.text_stream:
            yield trozo
        if stream.get_final_message().stop_reason == "max_tokens":
            yield "\n\n⚠️ (Respuesta cortada: se ha alcanzado el límite de tokens)"
