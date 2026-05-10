# weekly_report.py

from sheets_client import get_sheet


SOCIOS = ["Beyder", "Jheison"]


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


def weekly_report():
    jornadas = get_records("Jornadas_Diarias")
    gastos = get_records("Gastos")
    ingresos = get_records("Ingresos")
    avances = get_records("Avances_Trabajo")
    pendientes = get_records("Deudas_Pendientes")
    trabajadores = get_records("Trabajadores")

    horas_por_trabajador = {}

    for row in jornadas:
        trabajador = str(row.get("Trabajador", "")).strip()
        horas = number(row.get("Horas", 0))
        if trabajador:
            horas_por_trabajador[trabajador] = horas_por_trabajador.get(trabajador, 0) + horas

    pagos_estimados = {}

    for trabajador, horas in horas_por_trabajador.items():
        info = next((r for r in trabajadores if normalize(r.get("Nombre", "")) == normalize(trabajador)), {})
        pago_dia = number(info.get("Pago por día", 0))
        pago_hora = number(info.get("Pago por hora", 0))

        horas_dia = 9
        notas = str(info.get("Notas", ""))
        if "Horas por día:" in notas:
            try:
                horas_dia = number(notas.split("Horas por día:")[1].split("|")[0])
            except Exception:
                pass

        if pago_hora:
            pagos_estimados[trabajador] = horas * pago_hora
        elif pago_dia:
            pagos_estimados[trabajador] = (horas / horas_dia) * pago_dia
        else:
            pagos_estimados[trabajador] = 0

    total_pagos_trabajadores = sum(pagos_estimados.values())

    total_gastos = sum(number(row.get("Total", 0) or row.get("Monto", 0)) for row in gastos)
    total_ingresos = sum(number(row.get("Monto recibido", 0) or row.get("Monto", 0)) for row in ingresos)

    ganancia_neta = total_ingresos - total_gastos - total_pagos_trabajadores
    parte_por_socio = ganancia_neta / 2

    lines = [
        "📊 Reporte semanal",
        "",
        f"💵 Ingresos cobrados: ${round(total_ingresos, 2)}",
        f"💸 Gastos totales: ${round(total_gastos, 2)}",
        f"👷 Pagos estimados a trabajadores: ${round(total_pagos_trabajadores, 2)}",
        f"📈 Ganancia neta estimada: ${round(ganancia_neta, 2)}",
        "",
        "🤝 Reparto socios:",
        f"- Beyder: ${round(parte_por_socio, 2)}",
        f"- Jheison: ${round(parte_por_socio, 2)}",
        "",
        "👷 Horas y pagos estimados:"
    ]

    for trabajador, horas in horas_por_trabajador.items():
        pago = pagos_estimados.get(trabajador, 0)
        lines.append(f"- {trabajador}: {horas} horas | Pago estimado: ${round(pago, 2)}")

    lines.append("")
    lines.append("🏗️ Avances:")
    for row in avances[:15]:
        lines.append(
            f"- Lote {row.get('Lote', '')}: {row.get('Cantidad', '')} "
            f"{row.get('Tipo de trabajo', '')} | Estado: {row.get('Estado', '')}"
        )

    lines.append("")
    lines.append("⚠️ Pendientes:")
    for row in pendientes[:10]:
        lines.append(f"- {row.get('Razón', '')} | Estado: {row.get('Estado', '')}")

    return "\n".join(lines)