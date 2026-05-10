# corrections.py

from sheets_client import get_sheet

SEARCHABLE_SHEETS = [
    "Trabajadores",
    "Jefes",
    "Proyectos",
    "Jornadas_Diarias",
    "Pagos_Trabajadores",
    "Avances_Trabajo",
    "Cobros_Por_Avance",
    "Gastos",
    "Ingresos",
    "Materiales",
    "Punch_List",
    "Deudas_Pendientes",
    "Memoria_Negocio",
]


def normalize(text):
    return str(text).strip().lower()


def find_matching_rows(search_text):
    results = []
    query = normalize(search_text)

    for sheet_name in SEARCHABLE_SHEETS:
        try:
            ws = get_sheet(sheet_name)
            rows = ws.get_all_records()
            headers = ws.row_values(1)

            for index, row in enumerate(rows, start=2):
                row_text = normalize(" ".join(str(v) for v in row.values()))

                if query in row_text or any(word in row_text for word in query.split()):
                    results.append({
                        "sheet": sheet_name,
                        "row_number": index,
                        "headers": headers,
                        "row": row
                    })
        except Exception:
            continue

    return results


def update_matching_row(search_text, updates):
    matches = find_matching_rows(search_text)

    if not matches:
        return False, "No encontré ninguna fila para corregir."

    if len(matches) > 1:
        lines = ["Encontré varias coincidencias. Necesito que seas más específico:"]
        for i, match in enumerate(matches[:8], start=1):
            lines.append(f"{i}. Hoja: {match['sheet']} | Fila: {match['row_number']} | {match['row']}")
        return False, "\n".join(lines)

    match = matches[0]
    ws = get_sheet(match["sheet"])
    headers = match["headers"]
    row_number = match["row_number"]

    changed = []

    for column_name, new_value in updates.items():
        if column_name in headers:
            col_index = headers.index(column_name) + 1
            ws.update_cell(row_number, col_index, new_value)
            changed.append(f"{column_name} → {new_value}")

    if not changed:
        return False, "Encontré la fila, pero ninguna columna coincidió con los nombres enviados."

    return True, f"Corregido en {match['sheet']} fila {row_number}: " + ", ".join(changed)


def delete_matching_row(search_text):
    matches = find_matching_rows(search_text)

    if not matches:
        return False, "No encontré ninguna fila para borrar."

    if len(matches) > 1:
        lines = ["Encontré varias coincidencias. Necesito que seas más específico antes de borrar:"]
        for i, match in enumerate(matches[:8], start=1):
            lines.append(f"{i}. Hoja: {match['sheet']} | Fila: {match['row_number']} | {match['row']}")
        return False, "\n".join(lines)

    match = matches[0]
    ws = get_sheet(match["sheet"])
    ws.delete_rows(match["row_number"])

    return True, f"Borrado en {match['sheet']} fila {match['row_number']}."