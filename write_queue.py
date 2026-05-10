# write_queue.py
# Cola de escritura a Google Sheets con:
# - Retry exponencial ante rate limit (429)
# - Respaldo local en JSONL si Sheets falla permanentemente
# - Reintento diferido de escrituras fallidas

import json
import os
import time
import logging
from datetime import datetime

import gspread

logger = logging.getLogger(__name__)

FALLBACK_FILE = os.path.join(
    os.path.dirname(os.path.abspath(__file__)),
    "sheets_fallback.jsonl"
)


def safe_append_row(ws, row, retries=5):
    """
    Agrega una fila a Google Sheets con retry exponencial.
    Si falla después de todos los intentos, guarda en respaldo local.
    """
    for attempt in range(retries):
        try:
            ws.append_row(row, value_input_option="USER_ENTERED")
            return True

        except gspread.exceptions.APIError as e:
            status = str(e)

            if "429" in status:
                wait = min(5 * (2 ** attempt), 60)
                logger.warning(f"Rate limit Google Sheets. Esperando {wait}s (intento {attempt + 1}/{retries})")
                time.sleep(wait)

            elif "500" in status or "503" in status:
                wait = 10 * (attempt + 1)
                logger.warning(f"Error servidor Google Sheets ({status[:50]}). Esperando {wait}s")
                time.sleep(wait)

            elif "400" in status and "quota" in status.lower():
                wait = 30
                logger.warning(f"Cuota excedida. Esperando {wait}s")
                time.sleep(wait)

            else:
                # Error no recuperable, intentamos una vez más y luego guardamos
                if attempt == retries - 1:
                    logger.error(f"Error no recuperable en Sheets: {status[:200]}")
                    _save_fallback(ws, row)
                    return False
                time.sleep(5)

        except Exception as e:
            logger.error(f"Error inesperado en Sheets: {e}")
            if attempt == retries - 1:
                _save_fallback(ws, row)
                return False
            time.sleep(5)

    # Si llegamos aquí, todos los intentos fallaron
    _save_fallback(ws, row)
    return False


def _save_fallback(ws, row):
    """Guarda en archivo JSONL local como respaldo."""
    try:
        entry = {
            "timestamp": datetime.now().isoformat(),
            "sheet": ws.title if hasattr(ws, 'title') else "unknown",
            "row": row,
            "saved": False,
        }
        with open(FALLBACK_FILE, "a", encoding="utf-8") as f:
            f.write(json.dumps(entry, ensure_ascii=False) + "\n")
        logger.info(f"Fila guardada en respaldo local: {FALLBACK_FILE}")
    except Exception as e:
        logger.error(f"No se pudo guardar respaldo local: {e}")


def retry_fallback():
    """
    Reintenta enviar las filas pendientes del archivo de respaldo a Sheets.
    Ejecutar periódicamente o al inicio del bot.
    """
    if not os.path.exists(FALLBACK_FILE):
        return 0

    retries = 3
    recovered = 0
    pending = []

    with open(FALLBACK_FILE, "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line:
                try:
                    pending.append(json.loads(line))
                except json.JSONDecodeError:
                    continue

    if not pending:
        return 0

    # Escribir solo las que no se han recuperado
    still_pending = []
    for entry in pending:
        if entry.get("saved"):
            continue

        try:
            from sheets_client import get_sheet
            ws = get_sheet(entry["sheet"])
            for attempt in range(retries):
                try:
                    ws.append_row(entry["row"], value_input_option="USER_ENTERED")
                    entry["saved"] = True
                    recovered += 1
                    break
                except gspread.exceptions.APIError:
                    time.sleep(5)
                    continue
                except Exception:
                    time.sleep(5)
                    continue

            if not entry.get("saved"):
                still_pending.append(entry)

        except Exception:
            still_pending.append(entry)

    # Reescribir el archivo con lo que aún queda pendiente
    with open(FALLBACK_FILE, "w", encoding="utf-8") as f:
        for entry in still_pending:
            f.write(json.dumps(entry, ensure_ascii=False) + "\n")

    return recovered
