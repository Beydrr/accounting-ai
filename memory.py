# memory.py

from datetime import datetime
from sheets_client import append_row


def today():
    return datetime.now().strftime("%Y-%m-%d")


def now_time():
    return datetime.now().strftime("%H:%M:%S")


def save_historial(user, message, resumen, acciones, estado="procesado", notas=""):
    append_row("Registros", [
        today(),
        now_time(),
        user,
        "texto",
        message,
        resumen,
        "multi_accion",
        estado,
        "",
        f"Acciones: {acciones} | {notas}"
    ])


def save_pendiente(user, original, pregunta, contexto="", accion_pendiente=""):
    append_row("Deudas_Pendientes", [
        today(),
        user,
        "duda_pendiente",
        "",
        "",
        pregunta,
        "",
        "pendiente",
        f"Contexto: {contexto} | Acción pendiente: {accion_pendiente} | Mensaje original: {original}"
    ])


def save_memoria(tipo, nombre, descripcion, relacion="", estado="activo", notas=""):
    append_row("Reglas", [
        f"{tipo}: {nombre}",
        descripcion,
        relacion,
        estado,
        notas
    ])