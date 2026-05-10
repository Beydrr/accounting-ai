# telegram_handlers.py

import os

from telegram import Update
from telegram.ext import ContextTypes

from image_optimizer import optimize_image
from audio_handler import transcribe_audio
from image_handler import analyze_image
from drive_handler import upload_file_to_drive
from house_modeler import analyze_house_model, save_house_model
from ai_agent import analyze_message
from actions import execute_action
from memory import save_historial
from memory_manager import (
    load_memory,
    update_memory,
    set_pending_action,
    clear_pending_action,
)


async def handle_message(update: Update, context: ContextTypes.DEFAULT_TYPE):
    text = update.message.text or ""

    tg_user = update.message.from_user
    first_name = tg_user.first_name or "usuario"
    telegram_id = str(tg_user.id)
    username = tg_user.username or ""

    user_context = {
        "telegram_id": telegram_id,
        "first_name": first_name,
        "username": username,
    }

    memory = load_memory()

    if update.message.voice:
        voice = await update.message.voice.get_file()
        os.makedirs("temp_audio", exist_ok=True)
        audio_path = f"temp_audio/{update.message.message_id}.ogg"

        await voice.download_to_drive(audio_path)
        await update.message.reply_text("🎤 Transcribiendo audio...")

        text = transcribe_audio(audio_path)
        await update.message.reply_text(f"📝 Audio entendido:\n{text}")

        try:
            os.remove(audio_path)
        except Exception:
            pass

    if update.message.photo:
        os.makedirs("temp_images", exist_ok=True)

        photo = update.message.photo[-1]
        photo_file = await photo.get_file()

        image_path = f"temp_images/{update.message.message_id}.jpg"
        optimized_path = f"temp_images/{update.message.message_id}_small.jpg"

        await photo_file.download_to_drive(image_path)

        optimize_image(
            image_path,
            optimized_path,
            max_width=1024,
            quality=70
        )

        caption = update.message.caption or ""

        await update.message.reply_text("📸 Analizando imagen...")

        try:
            drive_link = upload_file_to_drive(
                optimized_path,
                f"evidencia_{update.message.message_id}.jpg"
            )
        except Exception:
            drive_link = f"Archivo local: {optimized_path}"
            await update.message.reply_text(
                "⚠️ No pude subir la imagen a Drive. La usaré localmente."
            )

        image_summary = analyze_image(optimized_path, caption)

        model_result = analyze_house_model(
            image_summary=image_summary,
            drive_link=drive_link
        )

        model_save = save_house_model(model_result)

        await update.message.reply_text(
            f"🏠 {model_save['message']}"
        )

        text = f"""
El usuario envió una imagen.

Caption:
{caption}

Análisis visual:
{image_summary}

Link de Google Drive:
{drive_link}

Modelo de casa:
{model_save['message']}

Clasifica y guarda esta información en el sistema contable.
Si es evidencia de trabajo, guárdala como evidencia/avance.
Si es factura, guárdala como factura/gasto.
"""

        try:
            os.remove(image_path)
            os.remove(optimized_path)
        except Exception:
            pass

    try:
        short_yes = [
            "si", "sí", "ok", "okay", "correcto", "hazlo",
            "dale", "confirmo", "yes", "sí claro", "si claro",
            "confirmado", "borra", "bórralo"
        ]
        clean_text = text.lower().strip()

        if clean_text in short_yes:
            pending_action = memory.get("pending_action")

            if pending_action:
                pending_action["accion"] = "guardar"

                if "datos" not in pending_action or not isinstance(pending_action["datos"], dict):
                    pending_action["datos"] = {}

                pending_action["datos"]["confirmado"] = "true"

                ok, sheet, message = execute_action(
                    pending_action,
                    first_name,
                    text,
                    user_context=user_context
                )

                clear_pending_action()

                save_historial(
                    user=first_name,
                    message=text,
                    resumen="Confirmación de acción pendiente",
                    acciones=1,
                    estado="confirmado"
                )

                if ok:
                    await update.message.reply_text(f"✅ {message}")
                else:
                    await update.message.reply_text(f"⚠️ {message}")

                return

        pending_action = memory.get("pending_action")

        if pending_action:
            text_for_ai = f"""
Hay una acción pendiente anterior:

{pending_action}

El usuario respondió:
{text}

Usa esta respuesta para completar la acción pendiente si tiene sentido.
NO crees una regla nueva.
NO crees una acción diferente si la respuesta completa la pendiente.

Ejemplos:
- Si falta tipo_trabajo y el usuario dice "tipo de trabajo es geibo", completa tipo_trabajo = geibo.
- Si falta monto y el usuario dice "300", completa el monto.
- Si falta nombre del jefe y el usuario da un nombre, completa jefe/nombre.
- Si falta lote y el usuario dice "lote 209", completa lote = 209.

Devuelve SOLO JSON válido.
"""
        else:
            text_for_ai = text

        analysis = analyze_message(text_for_ai)
        resumen = analysis.get("resumen_general", "")
        actions = analysis.get("acciones", [])

        save_historial(
            user=first_name,
            message=text,
            resumen=resumen,
            acciones=len(actions),
            estado="procesando"
        )

        if not actions:
            await update.message.reply_text("❓ No detecté nada para registrar.")
            return

        saved = 0
        pending = 0
        lines = []

        for action in actions:
            ok, sheet, message = execute_action(
                action,
                first_name,
                text,
                user_context=user_context
            )

            data = action.get("datos", {}) or {}
            if not isinstance(data, dict):
                data = {}

            if ok:
                clear_pending_action()

                if data.get("trabajador"):
                    update_memory("last_worker", data.get("trabajador"))

                if data.get("proyecto"):
                    update_memory("last_project", data.get("proyecto"))

                update_memory("last_context", text)

                saved += 1
                lines.append(f"✅ {message}")
            else:
                set_pending_action(action)
                pending += 1
                lines.append(f"❓ {message}")

        if not lines:
            lines.append("❓ No hice cambios.")

        report = "\n".join(lines)
        await update.message.reply_text(report)

    except Exception as e:
        save_historial(
            user=first_name,
            message=text,
            resumen="Error procesando mensaje",
            acciones=0,
            estado="error",
            notas=str(e)
        )

        await update.message.reply_text(f"⚠️ Error:\n{e}")