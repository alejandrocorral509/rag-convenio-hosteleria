"""Genera los datos del RAG a partir del PDF del convenio. Solo hace falta ejecutarlo una vez.

PDF del BOP -> texto -> limpieza -> trozos (trozos.json) -> vectores con Voyage (vectores-voyage.json)

Uso (desde la carpeta del repo):
    python -m preparar.preparar_datos
"""

import json
import re
import time
from pathlib import Path

import voyageai
from dotenv import load_dotenv
from pypdf import PdfReader

load_dotenv()

CARPETA_DATOS = Path(__file__).resolve().parent.parent / "datos"
RUTA_PDF = CARPETA_DATOS / "convenio-hosteleria-cadiz.pdf"
MODELO_VOYAGE = "voyage-4"

TAMANO_MAXIMO = 1500  # Caracteres por trozo
SOLAPE = 200  # Caracteres que se repiten entre trozos seguidos de una sección larga
TANDA = 25  # Trozos por petición a Voyage (~8.000 tokens)
ESPERA = 61  # Segundos entre tandas (límite sin tarjeta: 10.000 tokens por minuto)

# El PDF es un boletín entero del BOP: el convenio va entre estas dos frases
INICIO = "Visto el texto Convenio Colectivo provincial de Hostelería de Cádiz"
FIN = "Firmas."


def leer_pdf():
    lector = PdfReader(RUTA_PDF)
    return "\n".join(pagina.extract_text() for pagina in lector.pages)


def limpiar(texto):
    """Recorta el convenio (buscando texto, no por número de línea) y quita las cabeceras de página."""
    desde = texto.find(INICIO)
    hasta = texto.find(FIN, desde)
    texto = texto[desde:hasta]

    lineas = []
    for linea in texto.splitlines():
        limpia = linea.strip()
        if limpia.startswith("Página") or "B.O.P. DE CADIZ NUM. 153" in limpia:
            continue
        lineas.append(linea)
    return "\n".join(lineas)


def partir(seccion):
    """Si la sección es muy larga, la parto en trozos que se solapan un poco."""
    if len(seccion) <= TAMANO_MAXIMO:
        return [seccion]
    partes = []
    inicio = 0
    while True:
        fin = inicio + TAMANO_MAXIMO
        partes.append(seccion[inicio:fin])
        if fin >= len(seccion):
            break
        inicio = fin - SOLAPE
    return partes


def trocear(texto):
    """Un trozo por artículo, sección sin "ART." y tabla salarial de cada año."""
    secciones = re.split(
        r"\n(?=\s*(?:ART\.\s*\d+|DISPOSICIONES ADICIONALES|PROTOCOLO DE ACOSO|ANEXO [IV]+\b|TABLA SALARIAL \d{4}))",
        texto,
    )
    trozos = []
    for seccion in secciones:
        seccion = seccion.strip()
        if len(seccion) < 50:  # Por ejemplo, la línea suelta "ANEXO III"
            continue
        titulo = seccion.splitlines()[0][:60]
        if titulo.startswith("TABLA SALARIAL"):
            titulo = "ANEXO III · " + titulo  # Para poder citarla como Anexo III
        for parte in partir(seccion):
            trozos.append({"id": len(trozos), "titulo": titulo, "texto": parte})
    return trozos


def calcular_vectores(trozos):
    voyage = voyageai.Client()
    textos = [t["titulo"] + "\n" + t["texto"] for t in trozos]
    vectores = []
    for inicio in range(0, len(textos), TANDA):
        if inicio > 0:
            time.sleep(ESPERA)
        tanda = textos[inicio:inicio + TANDA]
        vectores += voyage.embed(tanda, model=MODELO_VOYAGE, input_type="document").embeddings
        print(f"   Vectores: {len(vectores)}/{len(textos)}")
    return vectores


if __name__ == "__main__":
    texto = limpiar(leer_pdf())
    print("Caracteres del convenio:", len(texto))

    trozos = trocear(texto)
    print("Trozos:", len(trozos))
    with open(CARPETA_DATOS / "trozos.json", "w", encoding="utf-8") as archivo:
        json.dump(trozos, archivo, ensure_ascii=False, indent=2)

    print("Calculando vectores con Voyage (unos 5 minutos sin tarjeta)...")
    vectores = calcular_vectores(trozos)
    with open(CARPETA_DATOS / "vectores-voyage.json", "w", encoding="utf-8") as archivo:
        json.dump(vectores, archivo)
    print("Listo.")
