# main.py
# Punto de entrada del bot contable.
# Inicia el bot de Telegram conectado a DeepSeek + OpenAI + Google Sheets.

import logging
import sys

from telegram.ext import (
    ApplicationBuilder,
    MessageHandler,
    filters
)

from config import TELEGRAM_TOKEN
from telegram_handlers import handle_message

# Configurar logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
    handlers=[
        logging.StreamHandler(sys.stdout),
    ]
)

logger = logging.getLogger(__name__)


def main():
    logger.info("Iniciando bot contable...")

    # Verificar dependencias críticas
    try:
        from config import (
            DEEPSEEK_API_KEY, OPENAI_API_KEY,
            SPREADSHEET_NAME, SERVICE_ACCOUNT_FILE
        )
        logger.info(f"Configuración: Sheets='{SPREADSHEET_NAME}', "
                     f"ServiceAccount={'OK' if SERVICE_ACCOUNT_FILE else 'FALTA'}")
    except Exception as e:
        logger.error(f"Error en configuración: {e}")
        sys.exit(1)

    app = ApplicationBuilder().token(TELEGRAM_TOKEN).build()

    app.add_handler(
        MessageHandler(
            filters.TEXT | filters.VOICE | filters.PHOTO,
            handle_message
        )
    )

    logger.info("Bot contable modular iniciado. Esperando mensajes...")
    print("Bot contable modular iniciado...")

    app.run_polling()


if __name__ == "__main__":
    main()
