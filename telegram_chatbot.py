import os
from telegram import Update
from telegram.ext import (
    ApplicationBuilder, CommandHandler, MessageHandler, ConversationHandler,
    ContextTypes, filters
)

# Configuración
TOKEN = (os.getenv("TELEGRAM_BOT_TOKEN") or "").strip()
PRECIO_EMPANADA = 5000
COSTO_DOMICILIO = 3500
TIEMPO_MAX = 30

# Estados
ELEGIR_SABOR, PEDIR_CANTIDAD, PEDIR_NOMBRE, PEDIR_TELEFONO, PEDIR_DIRECCION, PEDIR_PAGO = range(6)
SABORES = {"1": "Pollo", "2": "Carne", "3": "Queso"}

def formatear(valor: int) -> str:
    return f"${valor:,.0f} COP".replace(",", ".")

def resumen_pedido(data: dict) -> str:
    q_p, q_c, q_q = data.get("Pollo", 0), data.get("Carne", 0), data.get("Queso", 0)
    subtotal = (q_p + q_c + q_q) * PRECIO_EMPANADA
    total = subtotal + COSTO_DOMICILIO
    lineas = [f"🥟 *Empanadas Las Delicias del Llano*"]
    if q_p: lineas.append(f"• Pollo x{q_p} = {formatear(q_p*PRECIO_EMPANADA)}")
    if q_c: lineas.append(f"• Carne x{q_c} = {formatear(q_c*PRECIO_EMPANADA)}")
    if q_q: lineas.append(f"• Queso x{q_q} = {formatear(q_q*PRECIO_EMPANADA)}")
    lineas.append(f"\n🧾 Subtotal: {formatear(subtotal)}")
    lineas.append(f"🚚 Domicilio: {formatear(COSTO_DOMICILIO)}")
    lineas.append(f"💰 *Total a pagar:* {formatear(total)}")
    lineas.append(f"\n⏱️ Tiempo máx. de entrega: {TIEMPO_MAX} minutos")
    lineas.append("\n👤 Datos de contacto")
    lineas.append(f"• Nombre: {data.get('nombre','—')}")
    lineas.append(f"• Teléfono: {data.get('telefono','—')}")
    lineas.append(f"• Dirección: {data.get('direccion','—')}")
    lineas.append(f"\n💳 Forma de pago: {data.get('pago','—')}")
    lineas.append("\n🙏 Gracias por su compra")
    return "\n".join(lineas)

# Conversación
async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    context.user_data.clear()
    await update.message.reply_text(
        "🥟 Bienvenido a *Empanadas Las Delicias del Llano*\n\n"
        "Escribe el número del sabor:\n1) Pollo\n2) Carne\n3) Queso\n0) Finalizar",
        parse_mode="Markdown"
    )
    return ELEGIR_SABOR

async def elegir_sabor(update: Update, context: ContextTypes.DEFAULT_TYPE):
    opcion = (update.message.text or "").strip()
    if opcion == "0":
        await update.message.reply_text("Escribe tu *nombre completo*:", parse_mode="Markdown")
        return PEDIR_NOMBRE
    if opcion not in SABORES:
        await update.message.reply_text("⚠️ Opción inválida. 1=Pollo, 2=Carne, 3=Queso, 0=Finalizar")
        return ELEGIR_SABOR
    context.user_data["sabor_actual"] = SABORES[opcion]
    await update.message.reply_text(f"¿Cantidad de empanadas de {SABORES[opcion]}?")
    return PEDIR_CANTIDAD

async def pedir_cantidad(update: Update, context: ContextTypes.DEFAULT_TYPE):
    cant = (update.message.text or "").strip()
    if not cant.isdigit():
        await update.message.reply_text("⚠️ Escribe un número entero.")
        return PEDIR_CANTIDAD
    cantidad = int(cant)
    sabor = context.user_data.pop("sabor_actual", None)
    if sabor:
        context.user_data[sabor] = context.user_data.get(sabor, 0) + cantidad
    await update.message.reply_text("➡️ Elige otro sabor (1/2/3) o 0 para finalizar.")
    return ELEGIR_SABOR

async def pedir_nombre(update: Update, context: ContextTypes.DEFAULT_TYPE):
    context.user_data["nombre"] = update.message.text.strip()
    await update.message.reply_text("Escribe tu *número de teléfono*:", parse_mode="Markdown")
    return PEDIR_TELEFONO

async def pedir_telefono(update: Update, context: ContextTypes.DEFAULT_TYPE):
    context.user_data["telefono"] = update.message.text.strip()
    await update.message.reply_text("Escribe tu *dirección de entrega*:", parse_mode="Markdown")
    return PEDIR_DIRECCION

async def pedir_direccion(update: Update, context: ContextTypes.DEFAULT_TYPE):
    context.user_data["direccion"] = update.message.text.strip()
    await update.message.reply_text(
        "Selecciona forma de pago:\n1) Efectivo contra entrega\n2) Transferencia Nequi"
    )
    return PEDIR_PAGO

async def pedir_pago(update: Update, context: ContextTypes.DEFAULT_TYPE):
    opcion = (update.message.text or "").strip()
    if opcion == "1":
        context.user_data["pago"] = "Efectivo contra entrega"
    elif opcion == "2":
        context.user_data["pago"] = "Transferencia por Nequi (sujeta a confirmación)"
    else:
        await update.message.reply_text("⚠️ Opción inválida. Elige 1 o 2.")
        return PEDIR_PAGO
    await update.message.reply_text(resumen_pedido(context.user_data), parse_mode="Markdown")
    return ConversationHandler.END

async def cancel(update: Update, context: ContextTypes.DEFAULT_TYPE):
    context.user_data.clear()
    await update.message.reply_text("❌ Pedido cancelado. Usa /start para comenzar de nuevo.")
    return ConversationHandler.END

def main():
    if not TOKEN or ":" not in TOKEN:
        raise RuntimeError("TOKEN inválido. Configura TELEGRAM_BOT_TOKEN en Render.")
    app = ApplicationBuilder().token(TOKEN).build()
    conv = ConversationHandler(
        entry_points=[CommandHandler("start", start)],
        states={
            ELEGIR_SABOR: [MessageHandler(filters.TEXT & ~filters.COMMAND, elegir_sabor)],
            PEDIR_CANTIDAD: [MessageHandler(filters.TEXT & ~filters.COMMAND, pedir_cantidad)],
            PEDIR_NOMBRE: [MessageHandler(filters.TEXT & ~filters.COMMAND, pedir_nombre)],
            PEDIR_TELEFONO: [MessageHandler(filters.TEXT & ~filters.COMMAND, pedir_telefono)],
            PEDIR_DIRECCION: [MessageHandler(filters.TEXT & ~filters.COMMAND, pedir_direccion)],
            PEDIR_PAGO: [MessageHandler(filters.TEXT & ~filters.COMMAND, pedir_pago)],
        },
        fallbacks=[CommandHandler("cancel", cancel)],
        allow_reentry=True,
    )
    app.add_handler(conv)
    print("✅ Bot iniciado en Render")
    app.run_polling(allowed_updates=Update.ALL_TYPES)

if __name__ == "__main__":
    main()
