"""Servidor web: el chat del convenio y la ruta que responde con streaming."""

from datetime import date
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.responses import FileResponse, PlainTextResponse, StreamingResponse
from pydantic import BaseModel

from app.rag import preguntar_en_directo

CARPETA_WEB = Path(__file__).resolve().parent.parent / "web"

# Límites para que nadie se gaste mi saldo de las APIs con la demo pública. Se reinician cada día.
LIMITE_POR_VISITANTE = 15  # Preguntas al día por visitante (por IP)
LIMITE_DIARIO = 150  # Preguntas al día entre todos
LARGO_MAXIMO = 300  # Caracteres por pregunta
USO = {"dia": date.today(), "total": 0, "por_visitante": {}}


def comprobar_limites(visitante: str) -> str | None:
    """Cuenta una pregunta más. Si se ha pasado algún límite, devuelve el aviso; si no, None."""
    if USO["dia"] != date.today():  # Día nuevo: vuelvo a contar desde cero
        USO["dia"] = date.today()
        USO["total"] = 0
        USO["por_visitante"] = {}

    if USO["total"] >= LIMITE_DIARIO:
        return "La demo ha llegado a su límite de preguntas por hoy. Vuelve mañana 🙂"

    del_visitante = USO["por_visitante"].get(visitante, 0)
    if del_visitante >= LIMITE_POR_VISITANTE:
        return "Has llegado al límite de preguntas de la demo por hoy. Vuelve mañana 🙂"

    USO["total"] += 1
    USO["por_visitante"][visitante] = del_visitante + 1
    return None


app = FastAPI(title="RAG del convenio de hostelería de Cádiz")


class Pregunta(BaseModel):
    mensaje: str


@app.get("/")
def chat():
    return FileResponse(CARPETA_WEB / "index.html")


@app.get("/salud")
def salud():
    """Para comprobar que el servidor está despierto."""
    return {"estado": "ok"}


@app.post("/preguntar")
def preguntar(pregunta: Pregunta, request: Request):
    mensaje = pregunta.mensaje.strip()
    if not mensaje:
        return PlainTextResponse("Escribe una pregunta 🙂")
    if len(mensaje) > LARGO_MAXIMO:
        return PlainTextResponse(f"La pregunta es muy larga: escríbela en menos de {LARGO_MAXIMO} caracteres.")

    # Cuento por IP. En Render, la IP real del visitante llega en la cabecera X-Forwarded-For
    ip = request.headers.get("x-forwarded-for", request.client.host).split(",")[0].strip()
    aviso = comprobar_limites(ip)
    if aviso:
        return PlainTextResponse(aviso)

    return StreamingResponse(preguntar_en_directo(mensaje), media_type="text/plain; charset=utf-8")
