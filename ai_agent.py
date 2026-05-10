# ai_agent.py
# Agente de análisis contable usando DeepSeek API.
# Recibe texto natural y devuelve JSON estructurado.

import json
import logging
from openai import OpenAI
from config import DEEPSEEK_API_KEY, DEEPSEEK_BASE_URL, DEEPSEEK_MODEL
from prompts import SYSTEM_PROMPT

logger = logging.getLogger(__name__)

client_ai = OpenAI(
    api_key=DEEPSEEK_API_KEY,
    base_url=DEEPSEEK_BASE_URL,
)


def analyze_message(text):
    """
    Analiza un mensaje de texto y devuelve JSON estructurado con acciones contables.
    Usa DeepSeek para reducir costos manteniendo calidad.
    """
    try:
        response = client_ai.chat.completions.create(
            model=DEEPSEEK_MODEL,
            messages=[
                {"role": "system", "content": SYSTEM_PROMPT},
                {
                    "role": "user",
                    "content": f"Mensaje del usuario:\n{text}\n\nDevuelve SOLO JSON válido."
                }
            ],
            temperature=0,
            # DeepSeek es más rápido con max_tokens más bajo
            max_tokens=2000,
        )

        raw = response.choices[0].message.content.strip()

        # Limpiar posibles markdown fences que DeepSeek a veces añade
        if raw.startswith("```json"):
            raw = raw[7:]
        if raw.startswith("```"):
            raw = raw[3:]
        if raw.endswith("```"):
            raw = raw[:-3]
        raw = raw.strip()

        return json.loads(raw)

    except json.JSONDecodeError as e:
        logger.warning(f"DeepSeek devolvió JSON inválido: {e}")
        logger.debug(f"Respuesta cruda: {raw[:500]}")
        return {
            "resumen_general": "La IA no devolvió JSON válido.",
            "acciones": [
                {
                    "accion": "preguntar",
                    "tipo": "desconocido",
                    "confianza": 0,
                    "resumen": "Error de formato",
                    "datos": {},
                    "pregunta": (
                        f"No pude organizar el mensaje. "
                        f"Hubo un error al procesar la respuesta de la IA."
                    )
                }
            ]
        }

    except Exception as e:
        logger.error(f"Error llamando a DeepSeek: {e}")
        return {
            "resumen_general": "Error al conectar con el servicio de IA.",
            "acciones": [
                {
                    "accion": "preguntar",
                    "tipo": "desconocido",
                    "confianza": 0,
                    "resumen": "Error de conexión",
                    "datos": {},
                    "pregunta": (
                        "Hubo un error de conexión con el servicio de IA. "
                        "Intenta de nuevo en unos segundos."
                    )
                }
            ]
        }
