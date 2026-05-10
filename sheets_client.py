# sheets_client.py

import gspread
from google.oauth2.service_account import Credentials

from config import SERVICE_ACCOUNT_FILE, SPREADSHEET_NAME


SCOPES = [
    "https://www.googleapis.com/auth/spreadsheets",
    "https://www.googleapis.com/auth/drive",
]


DEFAULT_HEADERS = {
    "Lotes_Trabajados": [
        "Fecha",
        "Proyecto/Zona",
        "Lote",
        "Modelo",
        "Jefe",
        "Trabajo",
        "Estado",
        "Monto esperado",
        "Monto pagado",
        "Pendiente",
        "Evidencia",
        "Notas"
    ],
    "Registros": [
        "Fecha", "Hora", "Usuario", "Tipo de mensaje", "Mensaje original",
        "Resumen IA", "Tipo detectado", "Estado", "ID relacionado", "Notas"
    ],
    "Trabajadores": [
        "ID Trabajador", "Nombre", "Rol", "Pago por hora", "Pago por día",
        "Pago por proyecto", "Activo/Inactivo", "Teléfono", "Notas"
    ],
    "Jefes": [
        "ID Jefe", "Nombre", "Empresa", "Teléfono", "Email",
        "Forma de pago", "Estado", "Total debe", "Total pagado", "Notas"
    ],
    "Proyectos": [
        "ID Proyecto", "Nombre del proyecto", "Jefe", "Dirección",
        "Lote / Casa / Unidad", "Ciudad", "Estado del proyecto",
        "Fecha inicio", "Fecha final", "Precio acordado", "Total cobrado",
        "Total gastado", "Ganancia estimada", "Notas"
    ],
    "Jornadas_Diarias": [
        "Fecha", "Trabajador", "Horas", "Proyecto/Lote", "Ubicación",
        "Rol", "Monto estimado", "Estado pago", "Notas"
    ],
    "Avances_Trabajo": [
        "Fecha", "Proyecto", "Lote", "Ubicación", "Tipo de trabajo",
        "Cantidad", "Estado", "Precio acordado", "Precio pendiente",
        "Jefe", "Descripción", "Evidencia", "Notas"
    ],
    "Cobros_Por_Avance": [
        "Fecha", "Jefe", "Proyecto", "Lote", "Trabajo realizado",
        "Monto esperado", "Monto pagado", "Estado", "Notas"
    ],
    "Gastos": [
        "Fecha", "Categoría", "Proyecto", "Monto", "Tax", "Total",
        "Pagado por", "Método de pago", "Trabajo/Personal/Mixto",
        "Descripción", "Estado", "Notas"
    ],
    "Ingresos": [
        "Fecha", "Jefe", "Proyecto", "Monto recibido", "Método de pago",
        "Recibido por", "Concepto", "Estado", "Notas"
    ],
    "Deudas_Pendientes": [
        "Fecha", "Quién debe", "Tipo", "Proyecto", "Monto",
        "Razón", "Fecha esperada de pago", "Estado", "Notas"
    ],
    "Memoria_Negocio": [
        "Tipo", "Nombre", "Descripción", "Relación", "Estado",
        "Fecha creado", "Última actualización", "Notas"
    ],
    "Reglas": [
        "Regla", "Ejemplo", "Acción", "Estado", "Notas"
    ],
}


GENERIC_HEADERS = [
    "Fecha", "Hora", "Usuario", "Tipo", "Descripción",
    "Dato 1", "Dato 2", "Dato 3", "Estado", "Notas"
]


creds = Credentials.from_service_account_file(
    SERVICE_ACCOUNT_FILE,
    scopes=SCOPES
)

client = gspread.authorize(creds)
spreadsheet = client.open(SPREADSHEET_NAME)

_WORKSHEET_CACHE = {}


def load_worksheet_cache():
    global _WORKSHEET_CACHE
    _WORKSHEET_CACHE = {
        ws.title: ws for ws in spreadsheet.worksheets()
    }


def create_sheet(name, headers=None):
    headers = headers or DEFAULT_HEADERS.get(name) or GENERIC_HEADERS

    ws = spreadsheet.add_worksheet(
        title=name,
        rows=1000,
        cols=max(len(headers) + 3, 10)
    )

    ws.update("A1", [headers])
    ws.freeze(rows=1)

    ws.format("A1:Z1", {
        "textFormat": {"bold": True},
        "horizontalAlignment": "CENTER",
        "backgroundColor": {
            "red": 0.85,
            "green": 0.90,
            "blue": 1.0
        }
    })

    _WORKSHEET_CACHE[name] = ws
    return ws


def get_sheet(name, headers=None):
    if not _WORKSHEET_CACHE:
        load_worksheet_cache()

    if name in _WORKSHEET_CACHE:
        return _WORKSHEET_CACHE[name]

    return create_sheet(name, headers=headers)


def append_row(sheet_name, row, headers=None):
    from write_queue import safe_append_row

    ws = get_sheet(sheet_name, headers=headers)
    return safe_append_row(ws, row)


def clear_sheet_keep_headers(sheet_name):
    ws = get_sheet(sheet_name)
    values = ws.get_all_values()

    if len(values) > 1:
        ws.delete_rows(2, len(values))