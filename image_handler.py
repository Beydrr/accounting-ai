# image_handler.py
# Analiza imágenes usando OpenAI Vision (GPT-4.1-mini).
# DeepSeek no tiene visión, por eso mantenemos OpenAI aquí.

import base64
import logging
from openai import OpenAI
from config import OPENAI_API_KEY

logger = logging.getLogger(__name__)

client = OpenAI(api_key=OPENAI_API_KEY)


def analyze_image(image_path, caption=""):
    """
    Analiza una imagen usando OpenAI Vision.
    - Facturas/receipts: extrae tienda, total, tax, materiales
    - Trabajo construcción: describe estado, material, posibles problemas
    """
    try:
        with open(image_path, "rb") as image_file:
            image_base64 = base64.b64encode(image_file.read()).decode("utf-8")

        prompt = f"""
Analiza esta imagen para un negocio de construcción.

Si es factura/receipt, extrae:
- tienda
- total
- tax
- posibles materiales
- gasto de trabajo o personal si se puede saber

Si es trabajo de construcción, describe:
- qué se ve
- si parece antes, proceso, terminado o problema
- posible material/trabajo
- si hay punch o daño visible

Caption del usuario:
{caption}

Devuelve un resumen claro en español.
"""

        response = client.chat.completions.create(
            model="gpt-4.1-mini",
            messages=[
                {
                    "role": "system",
                    "content": "Eres un analista visual para contabilidad y trabajos de construcción."
                },
                {
                    "role": "user",
                    "content": [
                        {"type": "text", "text": prompt},
                        {
                            "type": "image_url",
                            "image_url": {
                                "url": f"data:image/jpeg;base64,{image_base64}"
                            }
                        }
                    ]
                }
            ],
            temperature=0,
            max_tokens=1000,
        )

        return response.choices[0].message.content

    except FileNotFoundError:
        logger.error(f"Archivo de imagen no encontrado: {image_path}")
        return f"No se pudo encontrar la imagen: {image_path}"

    except Exception as e:
        logger.error(f"Error analizando imagen con OpenAI Vision: {e}")
        return f"No se pudo analizar la imagen. Error: {str(e)[:200]}"
