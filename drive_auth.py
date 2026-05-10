# drive_auth.py
# Autenticación para Google Drive usando Service Account
# (mismo método que sheets_client.py para consistencia)

import os
from google.oauth2.service_account import Credentials
from config import SERVICE_ACCOUNT_FILE

SCOPES = [
    "https://www.googleapis.com/auth/spreadsheets",
    "https://www.googleapis.com/auth/drive",
]


def get_drive_credentials():
    """
    Obtiene credenciales de Google Drive usando service account.
    """
    if not os.path.exists(SERVICE_ACCOUNT_FILE):
        raise FileNotFoundError(
            f"No se encuentra el archivo de service account: {SERVICE_ACCOUNT_FILE}"
        )

    creds = Credentials.from_service_account_file(
        SERVICE_ACCOUNT_FILE,
        scopes=SCOPES
    )
    return creds
