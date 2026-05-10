# query_engine.py

from sheets_client import get_sheet
from weekly_report import weekly_report

def get_records(sheet_name):
    try:
        return get_sheet(sheet_name).get_all_records()
    except Exception:
        return []


def number(value):
    try:
        return float(str(value).replace("$", "").replace(",", "").strip())
    except Exception:
        return 0


def normalize(text):
    return str(text).strip().lower()


def find_worker_name(question):
    q = normalize(question)
    workers = get_records("Trabajadores")
    jornadas = get_records("Jornadas_Diarias")

    names = []

    for row in workers:
        name = str(row.get("Nombre", "")).strip()
        if name:
            names.append(name)

    for row in jornadas:
        name = str(row.get("Trabajador", "")).strip()
        if name and name not in names:
            names.append(name)

    for name in names:
        if normalize(name) in q:
            return name

    return None


def get_worker_info(worker_name):
    workers = get_records("Trabajadores")

    for row in workers:
        if normalize(row.get("Nombre", "")) == normalize(worker_name):
            return row

    return {}


def get_worker_jornadas(worker_name):
    rows = get_records("Jornadas_Diarias")
    matched = []

    for row in rows:
        if normalize(row.get("Trabajador", "")) == normalize(worker_name):
            matched.append(row)

    return matched


def query_worker_hours(question):
    worker_name = find_worker_name(question)

    if not worker_name:
        return None

    jornadas = get_worker_jornadas(worker_name)

    if not jornadas:
        return f"No encontré jornadas registradas para {worker_name}."

    total_hours = sum(number(row.get("Horas", 0)) for row in jornadas)

    lines = [
        f"🔎 Consulta: {question}",
        f"Trabajador: {worker_name}",
        f"Total horas encontradas: {total_hours}",
        "",
        "Detalle:"
    ]

    for row in jornadas:
        lines.append(
            f"- Fecha: {row.get('Fecha', '')} | "
            f"Horas: {row.get('Horas', '')} | "
            f"Proyecto/Lote: {row.get('Proyecto/Lote', '')} | "
            f"Ubicación: {row.get('Ubicación', '')}"
        )

    return "\n".join(lines)


def query_worker_debt(question):
    q = normalize(question)

    debt_keywords = [
        "debo",
        "deuda",
        "debe",
        "pagarle",
        "pagar",
        "cuánto le pago",
        "cuanto le pago",
        "cuánto le debo",
        "cuanto le debo"
    ]

    if not any(k in q for k in debt_keywords):
        return None

    worker_name = find_worker_name(question)

    if not worker_name:
        return "No sé a qué trabajador te refieres."

    worker = get_worker_info(worker_name)
    jornadas = get_worker_jornadas(worker_name)

    if not jornadas:
        return f"No encontré jornadas para {worker_name}."

    total_hours = sum(number(row.get("Horas", 0)) for row in jornadas)

    pay_per_day = number(worker.get("Pago por día", 0))
    pay_per_hour = number(worker.get("Pago por hora", 0))

    # Extraer horas por día desde notas si existe: "Horas por día: 9 | ..."
    hours_per_day = 0
    notes = str(worker.get("Notas", ""))

    if "Horas por día:" in notes:
        try:
            after = notes.split("Horas por día:")[1].split("|")[0].strip()
            hours_per_day = number(after)
        except Exception:
            hours_per_day = 0

    if not hours_per_day:
        hours_per_day = 9

    estimated_amount = 0
    method = ""

    if pay_per_hour:
        estimated_amount = total_hours * pay_per_hour
        method = f"{total_hours} horas × ${pay_per_hour}/hora"
    elif pay_per_day:
        estimated_days = total_hours / hours_per_day
        estimated_amount = estimated_days * pay_per_day
        method = f"{total_hours} horas ÷ {hours_per_day} horas/día × ${pay_per_day}/día"
    else:
        return (
            f"{worker_name} tiene {total_hours} horas registradas, "
            "pero no encontré su pago por día ni por hora en Trabajadores."
        )

    return (
        f"🔎 Consulta: {question}\n"
        f"Trabajador: {worker_name}\n"
        f"Horas registradas: {total_hours}\n"
        f"Cálculo: {method}\n"
        f"Pago estimado pendiente: ${round(estimated_amount, 2)}"
    )


def query_gas_expenses(question):
    q = normalize(question)

    if "gas" not in q and "gasolina" not in q:
        return None

    rows = get_records("Gastos")

    total = 0
    matched = []

    for row in rows:
        text = " ".join(str(v).lower() for v in row.values())

        if "gas" in text or "gasolina" in text:
            amount = number(row.get("Monto", 0) or row.get("Total", 0))
            total += amount
            matched.append(row)

    lines = [
        f"🔎 Consulta: {question}",
        f"Total gasto gas/gasolina: ${total}",
        "",
        "Detalle:"
    ]

    for row in matched:
        lines.append(
            f"- Fecha: {row.get('Fecha', '')} | "
            f"Monto: {row.get('Monto', '')} | "
            f"Descripción: {row.get('Descripción', '')}"
        )

    return "\n".join(lines)


def query_lote_work(question):
    q = normalize(question)
    rows = get_records("Avances_Trabajo")

    lote = None

    for word in q.split():
        cleaned = word.replace("#", "").replace(",", "").replace(".", "")

        if cleaned.isdigit():
            lote = cleaned
            break

    if not lote:
        return None

    matched = []

    for row in rows:
        if str(row.get("Lote", "")).strip() == lote:
            matched.append(row)

    if not matched:
        return f"No encontré avances para lote {lote}."

    lines = [
        f"🔎 Consulta: {question}",
        f"Lote: {lote}",
        "",
        "Trabajos encontrados:"
    ]

    for row in matched:
        lines.append(
            f"- Fecha: {row.get('Fecha', '')} | "
            f"Trabajo: {row.get('Tipo de trabajo', '')} | "
            f"Cantidad: {row.get('Cantidad', '')} | "
            f"Estado: {row.get('Estado', '')}"
        )

    return "\n".join(lines)


def query_pending(question):
    q = normalize(question)

    keywords = ["pendiente", "deuda", "debe", "faltante"]

    if not any(word in q for word in keywords):
        return None

    rows = get_records("Deudas_Pendientes")

    if not rows:
        return "No encontré pendientes."

    lines = [
        f"🔎 Consulta: {question}",
        "",
        "Pendientes encontrados:"
    ]

    for row in rows[:15]:
        lines.append(
            f"- Fecha: {row.get('Fecha', '')} | "
            f"Razón: {row.get('Razón', '')} | "
            f"Estado: {row.get('Estado', '')}"
        )

    return "\n".join(lines)

def query_cobro_lote(question):
    q = normalize(question)

    if "cobrar" not in q and "pagar" not in q and "debe" not in q:
        return None

    lote = None

    for word in q.split():
        cleaned = word.replace("#", "").replace(",", "").replace(".", "")
        if cleaned.isdigit():
            lote = cleaned
            break

    if not lote:
        return None

    cobros = get_records("Cobros_Por_Avance")
    avances = get_records("Avances_Trabajo")

    encontrados = []

    for row in cobros:
        if str(row.get("Lote", "")).strip() == lote:
            encontrados.append(row)

    total = 0

    for row in encontrados:
        total += number(row.get("Monto esperado", 0) or row.get("Monto", 0))

    if encontrados:
        return (
            f"💵 Lote {lote}\n"
            f"Total a cobrar: ${round(total, 2)}\n"
            f"Estado: pendiente"
        )

    for row in avances:
        if str(row.get("Lote", "")).strip() == lote:
            monto = number(row.get("Precio acordado", 0) or row.get("precio_acordado", 0))
            if monto:
                return (
                    f"💵 Lote {lote}\n"
                    f"Total a cobrar: ${round(monto, 2)}\n"
                    f"Estado: pendiente"
                )

    return f"No encontré monto pendiente para el lote {lote}."

def build_query_answer(question):
    q = normalize(question)

    if "resumen" in q or "reporte" in q or "semana" in q:
        return weekly_report()
    handlers = [
        query_cobro_lote,
        query_worker_debt,
        query_worker_hours,
        query_gas_expenses,
        query_lote_work,
        query_pending,
    ]

    for handler in handlers:
        try:
            answer = handler(question)

            if answer:
                return answer

        except Exception:
            continue

    return (
        "No encontré una consulta específica todavía.\n\n"
        "Actualmente puedo responder:\n"
        "- horas trabajadas por trabajador\n"
        "- cuánto se debe pagar a un trabajador\n"
        "- gastos de gas\n"
        "- trabajos por lote\n"
        "- pendientes y deudas"
    )