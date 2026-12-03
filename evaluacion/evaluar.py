"""Pasa las 30 preguntas de preguntas.py por el RAG y saca la nota.

Uso (desde la carpeta del repo):
    python -m evaluacion.evaluar sin_rag
    python -m evaluacion.evaluar rag
    python -m evaluacion.evaluar reescritura
"""

import json
import re
import sys
from pathlib import Path

from app.rag import MODELO_CLAUDE, claude, preguntar, texto_de
from evaluacion.preguntas import PREGUNTAS

MODO = sys.argv[1] if len(sys.argv) > 1 else "reescritura"
LIMITE = None  # Pon un número (p. ej. 3) para probar con pocas preguntas
CARPETA_RESULTADOS = Path(__file__).resolve().parent / "resultados"

INSTRUCCIONES_JUEZ = """Eres un corrector. Te doy una pregunta sobre un convenio laboral, la respuesta correcta y la respuesta de un asistente.

Decide si la respuesta del asistente es correcta:
- Debe contener el dato clave de la respuesta correcta y no contradecirla.
- No importa que añada más información ni que lo diga con otras palabras.
- Si la respuesta correcta dice que el convenio no lo regula, el asistente solo acierta si reconoce que no lo encuentra (sin inventarse un dato).

Contesta en la primera línea SOLO con CORRECTA o INCORRECTA, y en la segunda, el motivo en una frase."""


def normalizar(titulo):
    """'ART. 24º.- VACACIONES...' -> 'Art. 24'  |  'ANEXO III · TABLA...' -> 'Anexo III'"""
    articulo = re.match(r"\s*ART\.\s*(\d+)", titulo)
    if articulo:
        return f"Art. {int(articulo.group(1))}"
    anexo = re.match(r"\s*ANEXO ([IV]+)", titulo)
    if anexo:
        return f"Anexo {anexo.group(1)}"
    return titulo[:20]


def juzgar(item, respuesta):
    """LLM como juez: Claude compara la respuesta del RAG con la respuesta correcta."""
    mensaje = (
        f"Pregunta: {item['pregunta']}\n\n"
        f"Respuesta correcta: {item['respuesta']}\n\n"
        f"Respuesta del asistente:\n{respuesta}"
    )
    resultado = claude.messages.create(
        model=MODELO_CLAUDE,
        max_tokens=2048,
        system=INSTRUCCIONES_JUEZ,
        messages=[{"role": "user", "content": mensaje}],
    )
    veredicto = texto_de(resultado).strip()
    return veredicto.upper().startswith("CORRECTA"), veredicto


resultados = []
for numero, item in enumerate(PREGUNTAS[:LIMITE], start=1):
    respuesta, fragmentos = preguntar(item["pregunta"], modo=MODO)

    # ¿La búsqueda (más el contexto fijo) trajo los artículos que hacían falta?
    encontrados = {normalizar(datos["titulo"]) for datos, _ in fragmentos}
    esperados = item["articulos"]
    busqueda = None
    if esperados and MODO != "sin_rag":
        busqueda = sum(a in encontrados for a in esperados) / len(esperados)

    correcta, veredicto = juzgar(item, respuesta)

    marca = "✅" if correcta else "❌"
    extra = f"  (búsqueda {busqueda:.0%})" if busqueda is not None else ""
    print(f"{numero:>2}. {marca} [{item['tipo']}] {item['pregunta']}{extra}")

    resultados.append({
        **item,
        "respuesta_rag": respuesta,
        "encontrados": sorted(encontrados),
        "busqueda": busqueda,
        "correcta": correcta,
        "veredicto": veredicto,
    })

# --- Resumen ---
total = len(resultados)
aciertos = sum(r["correcta"] for r in resultados)
print(f"\n📊 Modo: {MODO}")
print(f"   Respuestas correctas: {aciertos}/{total} ({aciertos / total:.0%})")

busquedas = [r["busqueda"] for r in resultados if r["busqueda"] is not None]
if busquedas:
    print(f"   Búsqueda: encontró el {sum(busquedas) / len(busquedas):.0%} de los artículos necesarios")

print("   Por tipo:")
for tipo in ["directa", "sinonimo", "cifra", "sin_respuesta", "ambigua"]:
    del_tipo = [r for r in resultados if r["tipo"] == tipo]
    if del_tipo:
        bien = sum(r["correcta"] for r in del_tipo)
        print(f"     {tipo:<14} {bien}/{len(del_tipo)}")

# Lo guardo todo para revisar los fallos con calma
CARPETA_RESULTADOS.mkdir(exist_ok=True)
ruta = CARPETA_RESULTADOS / f"eval-{MODO}.json"
with open(ruta, "w", encoding="utf-8") as archivo:
    json.dump(resultados, archivo, ensure_ascii=False, indent=2)
print(f"\nDetalle guardado en {ruta}")
