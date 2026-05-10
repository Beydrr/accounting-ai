# config.py
# Configuración centralizada con variables de entorno.
# Soporta DeepSeek para texto y OpenAI para audio/visión.

import os
from dotenv import load_dotenv

load_dotenv()

# === Telegram ===
TELEGRAM_TOKEN = os.getenv("TELEGRAM_TOKEN")
if not TELEGRAM_TOKEN:
    raise ValueError("Falta TELEGRAM_TOKEN en .env")

# === DeepSeek (texto, clasificación, JSON) ===
DEEPSEEK_API_KEY = os.getenv("DEEPSEEK_API_KEY")
if not DEEPSEEK_API_KEY:
    raise ValueError("Falta DEEPSEEK_API_KEY en .env")

DEEPSEEK_BASE_URL = "https://api.deepseek.com/v1"
DEEPSEEK_MODEL = "deepseek-chat"

# === OpenAI (solo para Whisper y Vision) ===
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")
if not OPENAI_API_KEY:
    raise ValueError("Falta OPENAI_API_KEY en .env")

# === Google Sheets ===
SPREADSHEET_NAME = os.getenv("SPREADSHEET_NAME")
if not SPREADSHEET_NAME:
    raise ValueError("Falta SPREADSHEET_NAME en .env")

SERVICE_ACCOUNT_FILE = os.getenv("SERVICE_ACCOUNT_FILE")
if not SERVICE_ACCOUNT_FILE:
    raise ValueError("Falta SERVICE_ACCOUNT_FILE en .env")

# Convertir a ruta absoluta si es relativa
if not os.path.isabs(SERVICE_ACCOUNT_FILE):
    BASE_DIR = os.path.dirname(os.path.abspath(__file__))
    SERVICE_ACCOUNT_FILE = os.path.join(BASE_DIR, SERVICE_ACCOUNT_FILE)

# === Google Drive ===
DRIVE_FOLDER_ID = os.getenv("DRIVE_FOLDER_ID", "1lVKI0LQb3Dgv7-FonFnhPOxuRhRcB7Kz")
