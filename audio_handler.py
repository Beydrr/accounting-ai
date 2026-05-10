# audio_handler.py
# Transcripción de audio usando OpenAI Whisper.
# DeepSeek no tiene Whisper, por eso mantenemos OpenAI aquí.

import os
import logging
from openai import OpenAI
from config import OPENAI_API_KEY

logger = logging.getLogger(__name__)

client = OpenAI(api_key=OPENAI_API_KEY)


def transcribe_audio(file_path):
    """
    Transcribe un archivo de audio usando Whisper de OpenAI.
    Soportado: .ogg, .mp3, .wav, .m4a
    """
    if not os.path.exists(file_path):
        logger.error(f"Archivo de audio no encontrado: {file_path}")
        return ""

    try:
        with open(file_path, "rb") as audio_file:
            transcript = client.audio.transcriptions.create(
                model="whisper-1",
                file=audio_file
            )

        text = transcript.text.strip()
        logger.info(f"Audio transcrito: {len(text)} caracteres")
        return text

    except Exception as e:
        logger.error(f"Error transcribiendo audio con Whisper: {e}")
        return ""
