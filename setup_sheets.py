import gspread
from google.oauth2.service_account import Credentials

SERVICE_ACCOUNT_FILE = "contabilidad-494503-2dbbc5597836.json"
SPREADSHEET_NAME = "Construction Accounting"

SCOPES = [
    "https://www.googleapis.com/auth/spreadsheets",
    "https://www.googleapis.com/auth/drive"
]

TABS = {
    "Registros": [
        "Fecha", "Hora", "Usuario", "Tipo de mensaje", "Mensaje original",
        "Resumen IA", "Tipo detectado", "Estado", "ID relacionado", "Notas"
    ],
    "Proyectos": [
        "ID Proyecto", "Nombre del proyecto", "Jefe", "Dirección",
        "Lote / Casa / Unidad", "Ciudad", "Estado del proyecto",
        "Fecha inicio", "Fecha final", "Precio acordado", "Total cobrado",
        "Total gastado", "Ganancia estimada", "Notas"
    ],
    "Jefes": [
        "ID Jefe", "Nombre", "Empresa", "Teléfono", "Email",
        "Forma de pago", "Estado", "Total debe", "Total pagado", "Notas"
    ],
    "Trabajadores": [
        "ID Trabajador", "Nombre", "Rol", "Pago por hora", "Pago por día",
        "Pago por proyecto", "Activo/Inactivo", "Teléfono", "Notas"
    ],
    "Pagos_Trabajadores": [
        "Fecha", "Trabajador", "Proyecto", "Rol", "Horas", "Días",
        "Monto pagado", "Método de pago", "Pagado por", "Estado",
        "Descripción", "Notas"
    ],
    "Pagos_TuHermano_y_Tu": [
        "Fecha", "Persona", "Proyecto", "Tipo", "Monto",
        "Motivo", "Estado", "Notas"
    ],
    "Ingresos": [
        "Fecha", "Jefe", "Proyecto", "Monto recibido", "Método de pago",
        "Recibido por", "Concepto", "Estado", "Notas"
    ],
    "Gastos": [
        "Fecha", "Categoría", "Proyecto", "Monto", "Tax", "Total",
        "Pagado por", "Método de pago", "Trabajo/Personal/Mixto",
        "Descripción", "Estado", "Notas"
    ],
    "Materiales": [
        "Fecha", "Proyecto", "Material", "Cantidad", "Unidad",
        "Precio unitario", "Total", "Comprado por", "Tienda", "Estado", "Notas"
    ],
    "Facturas": [
        "Fecha", "Tienda", "Proyecto", "Total factura", "Total trabajo",
        "Total personal", "Tax", "Método de pago", "Quién compró",
        "Imagen/Archivo", "Estado", "Notas"
    ],
    "Evidencias": [
        "Fecha", "Hora", "Proyecto", "Tipo de evidencia", "Descripción",
        "Imagen/Archivo", "Ubicación", "Coordenadas", "Enviado por",
        "Estado del trabajo", "Notas"
    ],
    "Punch_List": [
        "Fecha", "Proyecto", "Área", "Problema", "Responsable",
        "Prioridad", "Estado", "Fecha límite", "Foto", "Notas"
    ],
    "Deudas_Pendientes": [
        "Fecha", "Quién debe", "Tipo", "Proyecto", "Monto",
        "Razón", "Fecha esperada de pago", "Estado", "Notas"
    ],
    "Resumen_Semanal": [
        "Semana", "Total ingresos", "Total gastos", "Total pagos trabajadores",
        "Total materiales", "Total tuyo", "Total hermano",
        "Ganancia neta", "Deudas pendientes", "Notas"
    ],
    "Reglas": [
        "Regla", "Ejemplo", "Acción", "Estado", "Notas"
    ],
}

def main():
    creds = Credentials.from_service_account_file(
        SERVICE_ACCOUNT_FILE,
        scopes=SCOPES
    )

    client = gspread.authorize(creds)
    spreadsheet = client.open(SPREADSHEET_NAME)

    # Crear hoja temporal para poder borrar todo lo anterior
    temp = spreadsheet.add_worksheet(title="TEMP_SETUP_DELETE", rows=10, cols=10)

    # Borrar todas las hojas viejas, incluyendo pruebas anteriores
    for ws in spreadsheet.worksheets():
        if ws.title != "TEMP_SETUP_DELETE":
            spreadsheet.del_worksheet(ws)

    # Crear hojas nuevas con columnas
    for tab_name, headers in TABS.items():
        ws = spreadsheet.add_worksheet(
            title=tab_name,
            rows=1000,
            cols=len(headers) + 3
        )

        ws.update("A1", [headers])
        ws.freeze(rows=1)

        # Formato básico
        ws.format("A1:Z1", {
            "textFormat": {"bold": True},
            "horizontalAlignment": "CENTER",
            "backgroundColor": {
                "red": 0.85,
                "green": 0.90,
                "blue": 1.0
            }
        })

    # Borrar hoja temporal
    spreadsheet.del_worksheet(temp)

    # Agregar reglas iniciales
    reglas = spreadsheet.worksheet("Reglas")
    reglas.append_rows([
        [
            "Nunca inventar datos",
            "Si falta el monto o la categoría",
            "Preguntar antes de guardar",
            "activa",
            "Regla principal del agente"
        ],
        [
            "Gas normalmente es gasto de trabajo",
            "Compré gas por 45",
            "Clasificar como gasolina salvo que diga personal",
            "activa",
            ""
        ],
        [
            "Si el mensaje es confuso",
            "Compré cosas por 120",
            "Crear pendiente y preguntar",
            "activa",
            ""
        ],
        [
            "Separar trabajo y personal",
            "De la factura solo 80 fue trabajo",
            "Guardar solo la parte de trabajo como gasto del negocio",
            "activa",
            ""
        ],
    ])

    print("✅ Google Sheets organizado correctamente.")
    print("✅ Pestañas creadas.")
    print("✅ Columnas creadas.")
    print("✅ Pruebas anteriores eliminadas.")

if __name__ == "__main__":
    main()
