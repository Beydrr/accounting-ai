# actions.py

from datetime import datetime
from sheets_client import get_sheet
from sheets_client import (
    append_row,
    clear_sheet_keep_headers,
    get_sheet
)

from memory import save_pendiente, save_memoria
from corrections import update_matching_row, delete_matching_row
from query_engine import build_query_answer

def find_existing_worker(nombre):

    ws = get_sheet("Trabajadores")

    rows = ws.get_all_records()

    for i, row in enumerate(rows, start=2):

        existing = str(row.get("Nombre", "")).strip().lower()

        if existing == str(nombre).strip().lower():
            return i, row

    return None, None
def today():
    return datetime.now().strftime("%Y-%m-%d")


def val(data, key, default=""):
    if not isinstance(data, dict):
        return default

    value = data.get(key, default)
    return "" if value is None else value


def missing(data, fields):
    if not isinstance(data, dict):
        return fields

    return [f for f in fields if not data.get(f)]


def get_sender_name(user, user_context=None):
    if not user_context:
        return user

    first_name = user_context.get("first_name") or user
    username = user_context.get("username") or ""
    telegram_id = user_context.get("telegram_id") or ""

    # Puedes ajustar estos nombres luego
    if first_name.lower() in ["bydr", "beyder", "andres", "andrés"]:
        return "Beyder"

    if first_name.lower() in ["jheison", "jheyson", "jason"]:
        return "Jheison"

    return first_name or username or telegram_id or user


def entity_exists(sheet_name, column_index, value):
    try:
        ws = get_sheet(sheet_name)
        values = ws.col_values(column_index)

        values_lower = [
            str(v).strip().lower()
            for v in values
        ]

        return str(value).strip().lower() in values_lower

    except Exception:
        return False


def auto_create_user(user_context=None):
    if not user_context:
        return

    telegram_id = user_context.get("telegram_id", "")
    first_name = user_context.get("first_name", "")
    username = user_context.get("username", "")

    if not telegram_id:
        return

    if entity_exists("Usuarios", 1, telegram_id):
        return

    nombre = get_sender_name(first_name, user_context)

    append_row("Usuarios", [
        telegram_id,
        nombre,
        username,
        "socio" if nombre in ["Beyder", "Jheison"] else "usuario",
        "sí" if nombre in ["Beyder", "Jheison"] else "no",
        today(),
        "Creado automáticamente desde Telegram"
    ], headers=[
        "Telegram_ID", "Nombre", "Username", "Rol", "Es socio", "Fecha creado", "Notas"
    ])


def auto_create_worker(name, role="", notes=""):
    if not name:
        return

    if entity_exists("Trabajadores", 2, name):
        return

    append_row("Trabajadores", [
        "",
        name,
        role,
        "",
        "",
        "",
        "activo",
        "",
        f"Creado automáticamente | {notes}"
    ])


def auto_create_boss(name, notes=""):
    if not name:
        return

    if entity_exists("Jefes", 2, name):
        return

    append_row("Jefes", [
        "",
        name,
        "",
        "",
        "",
        "",
        "activo",
        "",
        "",
        f"Creado automáticamente | {notes}"
    ])


def auto_create_project(project, notes=""):
    if not project:
        return

    if entity_exists("Proyectos", 2, project):
        return

    append_row("Proyectos", [
        "",
        project,
        "",
        "",
        "",
        "",
        "activo",
        today(),
        "",
        "",
        "",
        "",
        "",
        f"Creado automáticamente | {notes}"
    ])


def auto_create_location(location, notes=""):
    if not location:
        return

    if entity_exists("Memoria_Negocio", 2, location):
        return

    append_row("Memoria_Negocio", [
        "ubicacion",
        location,
        "Ubicación detectada automáticamente",
        "",
        "activa",
        today(),
        today(),
        notes
    ])


def auto_register_entities(data, user_context=None):
    if not isinstance(data, dict):
        return

    auto_create_user(user_context)

    worker = data.get("trabajador") or data.get("nombre")
    role = data.get("rol", "")

    if worker:
        auto_create_worker(
            worker,
            role=role,
            notes="Detectado automáticamente"
        )

    boss = data.get("jefe")

    if boss:
        auto_create_boss(
            boss,
            notes="Detectado automáticamente"
        )

    project = data.get("proyecto") or data.get("lote")

    if project:
        auto_create_project(
            str(project),
            notes="Detectado automáticamente"
        )

    location = data.get("ubicacion")

    if location:
        auto_create_location(
            location,
            notes="Detectada automáticamente"
        )


def detect_business_or_personal(categoria, descripcion):
    text = f"{categoria} {descripcion}".lower()

    negocio = [
        "gas", "gasolina", "ice", "hielo", "agua", "herramienta",
        "material", "siding", "clavo", "caulk", "peaje", "toll",
        "aceite", "carro", "truck", "compresor", "pistola"
    ]

    personal = [
        "ropa", "zapatos", "cine", "perfume", "juego", "personal"
    ]

    if any(w in text for w in negocio):
        return "trabajo"

    if any(w in text for w in personal):
        return "personal"

    return ""


def execute_action(action, user, original_message, user_context=None):

    if not isinstance(action, dict):
        save_pendiente(
            user,
            original_message,
            "La IA devolvió una acción inválida.",
            "",
            str(action)
        )
        return False, "Pendiente", "Acción inválida devuelta por IA."

    tipo = action.get("tipo", "desconocido")
    accion = action.get("accion", "guardar")
    data = action.get("datos", {}) or {}

    if not isinstance(data, dict):
        data = {}

    sender_name = get_sender_name(user, user_context)

    auto_register_entities(data, user_context=user_context)

    pregunta = action.get("pregunta")
    confianza = float(action.get("confianza", 0) or 0)

    if accion == "preguntar" or confianza < 0.70:
        save_pendiente(
            user=user,
            original=original_message,
            pregunta=pregunta or "Necesito más información.",
            contexto=action.get("resumen", ""),
            accion_pendiente=str(action)
        )

        return False, "Pendiente", pregunta or "Necesito más información."

    if tipo == "consulta":
        pregunta = val(data, "pregunta") or original_message
        respuesta = build_query_answer(pregunta)
        return True, "Consulta", respuesta

    if tipo == "usuario":
        auto_create_user(user_context)
        return True, "Usuarios", f"Usuario registrado/identificado: {sender_name}"

    if tipo == "nuevo_trabajador":

            req = missing(data, ["nombre"])

            if req:
                save_pendiente(
                    user,
                    original_message,
                    "Falta nombre del trabajador.",
                    "",
                    str(action)
                )

                return False, "Pendiente", "Falta nombre del trabajador."

            nombre = val(data, "nombre")

            ws = get_sheet("Trabajadores")

            row_number, existing = find_existing_worker(nombre)

            if row_number:

                current_rol = existing.get("Rol", "")
                current_hour = existing.get("Pago por hora", "")
                current_day = existing.get("Pago por día", "")

                new_rol = val(data, "rol") or current_rol
                new_hour = val(data, "pago_por_hora") or current_hour
                new_day = val(data, "pago_por_dia") or current_day

                ws.update(
                    f"C{row_number}:F{row_number}",
                    [[
                        new_rol,
                        new_hour,
                        new_day,
                        val(data, "pago_por_proyecto")
                    ]]
                )

                return True, "Trabajadores", f"Trabajador actualizado: {nombre}"

            append_row("Trabajadores", [
                val(data, "id_trabajador"),
                nombre,
                val(data, "rol"),
                val(data, "pago_por_hora"),
                val(data, "pago_por_dia"),
                val(data, "pago_por_proyecto"),
                val(data, "estado", "activo"),
                val(data, "telefono"),
                f"Horas por día: {val(data, 'horas_por_dia')} | {val(data, 'notas')}"
            ])

            return True, "Trabajadores", f"Trabajador registrado: {nombre}"


    if tipo == "gasto":
        req = missing(data, ["monto"])

        if req:
            save_pendiente(user, original_message, "Falta monto del gasto.", "", str(action))
            return False, "Pendiente", "Falta monto del gasto."

        categoria = val(data, "categoria")
        descripcion = val(data, "descripcion")
        tipo_gasto = val(data, "tipo_gasto") or detect_business_or_personal(categoria, descripcion)

        append_row("Gastos", [
            val(data, "fecha", today()),
            categoria,
            val(data, "proyecto"),
            val(data, "monto"),
            val(data, "tax"),
            val(data, "total", val(data, "monto")),
            val(data, "pagado_por", sender_name),
            val(data, "metodo_pago"),
            tipo_gasto,
            descripcion,
            val(data, "estado", "registrado"),
            val(data, "notas")
        ])

        return True, "Gastos", f"Gasto registrado: ${val(data, 'monto')} pagado por {sender_name}"

    if tipo == "gasto_personal":
        req = missing(data, ["monto"])

        if req:
            save_pendiente(user, original_message, "Falta monto del gasto personal.", "", str(action))
            return False, "Pendiente", "Falta monto del gasto personal."

        append_row("Gastos_Personales", [
            val(data, "fecha", today()),
            val(data, "persona", sender_name),
            val(data, "categoria"),
            val(data, "monto"),
            val(data, "descripcion"),
            val(data, "metodo_pago"),
            val(data, "estado", "registrado"),
            val(data, "notas")
        ], headers=[
            "Fecha", "Persona", "Categoría", "Monto", "Descripción",
            "Método de pago", "Estado", "Notas"
        ])

        return True, "Gastos_Personales", f"Gasto personal registrado para {sender_name}: ${val(data, 'monto')}"

    if tipo == "gasto_compartido":
        req = missing(data, ["total"])

        if req:
            save_pendiente(user, original_message, "Falta total del gasto compartido.", "", str(action))
            return False, "Pendiente", "Falta total del gasto compartido."

        participantes = val(data, "participantes")
        total = float(val(data, "total") or 0)

        if isinstance(participantes, list):
            participantes_lista = participantes
        else:
            participantes_lista = [
                p.strip() for p in str(participantes).replace(" y ", ",").split(",") if p.strip()
            ]

        if not participantes_lista:
            participantes_lista = [sender_name]

        por_persona = round(total / len(participantes_lista), 2)

        append_row("Gastos_Compartidos", [
            val(data, "fecha", today()),
            val(data, "pagado_por", sender_name),
            ", ".join(participantes_lista),
            total,
            por_persona,
            val(data, "categoria"),
            val(data, "tipo_gasto", "compartido"),
            val(data, "descripcion"),
            val(data, "estado", "registrado"),
            val(data, "notas")
        ], headers=[
            "Fecha", "Pagado por", "Participantes", "Total", "Por persona",
            "Categoría", "Negocio/Personal", "Descripción", "Estado", "Notas"
        ])

        return True, "Gastos_Compartidos", f"Gasto compartido registrado: ${total} / {len(participantes_lista)} = ${por_persona}"

    if tipo == "jornada_diaria":
        req = missing(data, ["trabajador"])

        if req:
            save_pendiente(user, original_message, "Falta trabajador en jornada.", "", str(action))
            return False, "Pendiente", "Falta trabajador en jornada."

        append_row("Jornadas_Diarias", [
            val(data, "fecha", today()),
            val(data, "trabajador"),
            val(data, "horas"),
            val(data, "proyecto"),
            val(data, "ubicacion"),
            val(data, "rol"),
            val(data, "monto_estimado"),
            val(data, "estado_pago", "pendiente"),
            f"Lote: {val(data, 'lote')} | {val(data, 'notas')}"
        ])

        return True, "Jornadas_Diarias", f"Jornada registrada: {val(data, 'trabajador')}"

    if tipo == "pago_trabajador":
        req = missing(data, ["trabajador"])

        if not val(data, "monto") and not val(data, "horas") and not val(data, "dias"):
            req.append("monto_o_horas_o_dias")

        if req:
            save_pendiente(user, original_message, f"Faltan datos para pago: {', '.join(req)}", "", str(action))
            return False, "Pendiente", f"Faltan datos para pago: {', '.join(req)}"

        append_row("Pagos_Trabajadores", [
            val(data, "fecha", today()),
            val(data, "trabajador"),
            val(data, "proyecto"),
            val(data, "rol"),
            val(data, "horas"),
            val(data, "dias"),
            val(data, "monto"),
            val(data, "metodo_pago"),
            val(data, "pagado_por", sender_name),
            val(data, "estado", "pagado"),
            val(data, "descripcion"),
            val(data, "notas")
        ])

        return True, "Pagos_Trabajadores", f"Pago registrado: {val(data, 'trabajador')}"

    if tipo == "avance_trabajo":
        req = missing(data, ["tipo_trabajo"])

        if req:
            save_pendiente(user, original_message, "Falta tipo de trabajo.", "", str(action))
            return False, "Pendiente", "Falta tipo de trabajo."

        append_row("Avances_Trabajo", [
            val(data, "fecha", today()),
            val(data, "proyecto"),
            val(data, "lote"),
            val(data, "ubicacion"),
            val(data, "tipo_trabajo"),
            val(data, "cantidad"),
            val(data, "estado", "terminado"),
            val(data, "precio_acordado"),
            val(data, "precio_pendiente"),
            val(data, "jefe"),
            val(data, "descripcion"),
            val(data, "evidencia"),
            val(data, "notas")
        ])

        return True, "Avances_Trabajo", f"Avance registrado: {val(data, 'tipo_trabajo')}"

    if tipo == "cobro_por_avance":
        append_row("Cobros_Por_Avance", [
            val(data, "fecha", today()),
            val(data, "jefe"),
            val(data, "proyecto"),
            val(data, "lote"),
            val(data, "trabajo_realizado"),
            val(data, "monto_esperado"),
            val(data, "monto_pagado"),
            val(data, "estado", "pendiente"),
            val(data, "notas")
        ])

        return True, "Cobros_Por_Avance", "Cobro por avance registrado."

    if tipo == "ingreso":
        req = missing(data, ["monto"])

        if req:
            save_pendiente(user, original_message, "Falta monto del ingreso.", "", str(action))
            return False, "Pendiente", "Falta monto del ingreso."

        append_row("Ingresos", [
            val(data, "fecha", today()),
            val(data, "jefe"),
            val(data, "proyecto"),
            val(data, "monto"),
            val(data, "metodo_pago"),
            val(data, "recibido_por", sender_name),
            val(data, "concepto"),
            val(data, "estado", "recibido"),
            val(data, "notas")
        ])

        return True, "Ingresos", f"Ingreso registrado: ${val(data, 'monto')}"

    if tipo == "correccion":
        buscar = val(data, "buscar")
        cambios = data.get("cambios", {})

        if not buscar:
            return False, "Pendiente", "Falta decir qué registro debo corregir."

        if not isinstance(cambios, dict) or not cambios:
            return False, "Pendiente", "Falta decir qué cambios debo hacer."

        ok, message = update_matching_row(buscar, cambios)
        return ok, "Corrección", message

    if tipo == "borrar_registro":
        buscar = val(data, "buscar")
        confirmado = str(val(data, "confirmado", "false")).lower()

        if not buscar:
            return False, "Pendiente", "Falta decir qué registro debo borrar."

        if confirmado != "true":
            return False, "Pendiente", "Para borrar necesito confirmación. Di: sí, borra ese registro."

        ok, message = delete_matching_row(buscar)
        return ok, "Borrado", message
    
    if tipo == "borrar_datos":
        objetivo = str(val(data, "objetivo", "")).strip().lower()
        confirmado = str(val(data, "confirmado", "false")).strip().lower()

        hojas_a_limpiar = [
            "Registros",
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
            "Gastos_Personales",
            "Gastos_Compartidos",
            "Modelos_Casas",
        ]

        if objetivo in ["todo", "todos", "contabilidad", "toda la contabilidad"]:
            if confirmado != "true":
                save_pendiente(
                    user,
                    original_message,
                    "Confirma si deseas borrar TODA la contabilidad de prueba.",
                    "",
                    str({
                        "accion": "guardar",
                        "tipo": "borrar_datos",
                        "confianza": 1,
                        "datos": {
                            "objetivo": "todo",
                            "confirmado": "true"
                        }
                    })
                )
                return False, "Pendiente", "Confirma: ¿borro toda la contabilidad de prueba?"

            for hoja in hojas_a_limpiar:
                try:
                    clear_sheet_keep_headers(hoja)
                except Exception:
                    pass

            return True, "Sistema", "Toda la contabilidad fue borrada. Quedaron solo los encabezados."

        if objetivo in ["trabajadores", "trabajador"]:
            if confirmado != "true":
                save_pendiente(
                    user,
                    original_message,
                    "Confirma si deseas borrar todos los trabajadores.",
                    "",
                    str({
                        "accion": "guardar",
                        "tipo": "borrar_datos",
                        "confianza": 1,
                        "datos": {
                            "objetivo": "trabajadores",
                            "confirmado": "true"
                        }
                    })
                )
                return False, "Pendiente", "Confirma: ¿borro todos los trabajadores?"

            clear_sheet_keep_headers("Trabajadores")
            return True, "Trabajadores", "Trabajadores borrados."
    
    if tipo == "nuevo_jefe":
        nombre = val(data, "nombre") or val(data, "jefe")

        if not nombre:
            save_pendiente(
                user,
                original_message,
                "Falta nombre del jefe.",
                "",
                str(action)
            )
            return False, "Pendiente", "Falta nombre del jefe."

        append_row("Jefes", [
            val(data, "id_jefe"),
            nombre,
            val(data, "empresa"),
            val(data, "telefono"),
            val(data, "email"),
            val(data, "forma_pago"),
            val(data, "estado", "activo"),
            val(data, "total_debe"),
            val(data, "total_pagado"),
            val(data, "notas")
        ])

        save_memoria(
            "jefe",
            nombre,
            f"Empresa: {val(data, 'empresa')} | Forma pago: {val(data, 'forma_pago')}",
            "jefe/cliente activo"
        )

        return True, "Jefes", f"Jefe registrado: {nombre}"
    
    if tipo == "nuevo_proyecto":
        proyecto = (
            val(data, "proyecto")
            or val(data, "nombre")
            or val(data, "lote")
        )

        if not proyecto:
            save_pendiente(
                user,
                original_message,
                "Falta nombre del proyecto o lote.",
                "",
                str(action)
            )
            return False, "Pendiente", "Falta nombre del proyecto/lote."

        append_row("Proyectos", [
            val(data, "id_proyecto"),
            proyecto,
            val(data, "jefe"),
            val(data, "direccion"),
            val(data, "lote"),
            val(data, "ciudad"),
            val(data, "estado", "activo"),
            val(data, "fecha_inicio", today()),
            val(data, "fecha_final"),
            val(data, "precio_acordado"),
            val(data, "total_cobrado"),
            val(data, "total_gastado"),
            val(data, "ganancia_estimada"),
            val(data, "notas")
        ])

        save_memoria(
            "proyecto",
            proyecto,
            f"Jefe: {val(data, 'jefe')} | Lote: {val(data, 'lote')}",
            "proyecto/lote activo"
        )

        return True, "Proyectos", f"Proyecto registrado: {proyecto}"

    if tipo == "lote_trabajado":
        lote = val(data, "lote")

        if not lote:
            save_pendiente(
                user,
                original_message,
                "Falta número de lote/casa.",
                "",
                str(action)
            )
            return False, "Pendiente", "Falta número de lote/casa."

        append_row("Lotes_Trabajados", [
            val(data, "fecha", today()),
            val(data, "proyecto"),
            lote,
            val(data, "modelo"),
            val(data, "jefe"),
            val(data, "trabajo"),
            val(data, "estado", "registrado"),
            val(data, "monto_esperado"),
            val(data, "monto_pagado"),
            val(data, "pendiente"),
            val(data, "evidencia"),
            val(data, "notas")
        ], headers=[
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
        ])

        return True, "Lotes_Trabajados", f"Lote registrado: {lote}"

    return False, "No soportado", f"Tipo no soportado todavía: {tipo}"