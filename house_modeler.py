# house_modeler.py

import json
from sheets_client import get_sheet, append_row
from openai import OpenAI
from config import OPENAI_API_KEY

client = OpenAI(api_key=OPENAI_API_KEY)


MODEL_SHEET = "Modelos_Casas"


HEADERS = [
    "Modelo_ID",
    "Pisos",
    "Siding",
    "Ubicación_Siding",
    "Gables",
    "Ventanas_Frente",
    "Ventanas_Derecha",
    "Ventanas_Izquierda",
    "Garage",
    "Distribución_Fachada",
    "Patrón_Visual",
    "Descripción_IA",
    "Imagen_Link",
    "Notas"
]


def ensure_model_sheet():
    ws = get_sheet(MODEL_SHEET, headers=HEADERS)
    return ws


def get_existing_models():
    try:
        ws = ensure_model_sheet()
        return ws.get_all_records()
    except Exception:
        return []


def analyze_house_model(image_summary, drive_link=""):
    existing_models = get_existing_models()

    prompt = f"""
Eres un clasificador visual especializado en siding y modelos de casas.

IMPORTANTE:
Ignora cosas que NO importan para siding:
- color de pintura
- árboles
- carros
- cielo
- personas
- decoración
- roof si no afecta siding

Enfócate SOLO en:
- cuántos pisos tiene
- dónde hay siding
- si el siding está solo en segundo piso o también primero
- cantidad y posición de ventanas
- gables
- posición de gables
- laterales
- garage
- trim/fascia si ayuda al siding
- distribución frontal
- patrón estructural visual

Modelos existentes:
{json.dumps(existing_models, ensure_ascii=False)}

Análisis visual recibido:
{image_summary}

Link de imagen:
{drive_link}

Debes decidir:
1. Si coincide con un modelo existente.
2. Si no coincide, crear un modelo nuevo.

Devuelve SOLO JSON válido con este formato:

{{
  "accion": "usar_modelo_existente o crear_modelo_nuevo",
  "confianza": 0.0,
  "modelo_id": "string",
  "datos": {{
    "pisos": "",
    "siding": "",
    "ubicacion_siding": "",
    "gables": "",
    "ventanas_frente": "",
    "ventanas_derecha": "",
    "ventanas_izquierda": "",
    "garage": "",
    "distribucion_fachada": "",
    "patron_visual": "",
    "descripcion_ia": "",
    "imagen_link": "{drive_link}",
    "notas": ""
  }}
}}
"""

    response = client.chat.completions.create(
        model="gpt-4.1-mini",
        messages=[
            {
                "role": "system",
                "content": "Devuelves solo JSON válido. Eres experto en siding y clasificación visual de casas."
            },
            {
                "role": "user",
                "content": prompt
            }
        ],
        temperature=0
    )

    raw = response.choices[0].message.content.strip()

    try:
        return json.loads(raw)
    except Exception:
        return {
            "accion": "crear_modelo_nuevo",
            "confianza": 0,
            "modelo_id": "",
            "datos": {
                "descripcion_ia": image_summary,
                "imagen_link": drive_link,
                "notas": f"Error leyendo JSON IA: {raw}"
            }
        }


def create_model_id():
    existing = get_existing_models()
    number = len(existing) + 1
    return f"MODELO-{number:03d}"


def save_house_model(model_result):
    ensure_model_sheet()

    accion = model_result.get("accion", "")
    datos = model_result.get("datos", {}) or {}

    if accion == "usar_modelo_existente":
        modelo_id = model_result.get("modelo_id", "")
        confianza = model_result.get("confianza", 0)

        return {
            "saved": False,
            "modelo_id": modelo_id,
            "message": f"Modelo: {modelo_id}"
        }

    modelo_id = model_result.get("modelo_id") or create_model_id()

    append_row(MODEL_SHEET, [
        modelo_id,
        datos.get("pisos", ""),
        datos.get("siding", ""),
        datos.get("ubicacion_siding", ""),
        datos.get("gables", ""),
        datos.get("ventanas_frente", ""),
        datos.get("ventanas_derecha", ""),
        datos.get("ventanas_izquierda", ""),
        datos.get("garage", ""),
        datos.get("distribucion_fachada", ""),
        datos.get("patron_visual", ""),
        datos.get("descripcion_ia", ""),
        datos.get("imagen_link", ""),
        datos.get("notas", "")
    ], headers=HEADERS)

    return {
        "saved": True,
        "modelo_id": modelo_id,
        "message": f"Nuevo modelo: {modelo_id}"
    }