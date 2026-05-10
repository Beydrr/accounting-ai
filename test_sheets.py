import gspread
from google.oauth2.service_account import Credentials
from datetime import datetime

SERVICE_ACCOUNT_FILE = "contabilidad-494503-2dbbc5597836.json"

SCOPES = [
    "https://www.googleapis.com/auth/spreadsheets",
    "https://www.googleapis.com/auth/drive"
]

creds = Credentials.from_service_account_file(
    SERVICE_ACCOUNT_FILE,
    scopes=SCOPES
)

client = gspread.authorize(creds)

sheet = client.open("Construction Accounting").sheet1

sheet.append_row([
    str(datetime.now()),
    "prueba",
    "Beyder",
    "Conexión desde el servidor funcionando",
    "0"
])

print("Registro enviado a Google Sheets")
