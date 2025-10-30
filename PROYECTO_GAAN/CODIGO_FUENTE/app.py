from flask import Flask, request
from twilio.twiml.messaging_response import MessagingResponse
import mysql.connector

app = Flask(__name__)

# --- CONFIGURACIÓN DE BASE DE DATOS ---
db_config = {
    "host": "localhost",
    "user": "root",  # tu usuario MySQL
    "password": "",  # tu contraseña MySQL
    "database": "gaan_db"  # nombre de tu base de datos
}

# --- MEMORIA TEMPORAL DE ESTADOS ---
estados = {}  # { "numero_cliente": "estado" }
productos_temp = {}  # almacena productos mostrados al cliente

# --- MENÚ PRINCIPAL ---
def menu_principal():
    menu = (
        "👋 *Bienvenido a Grupo GAAN*\n\n"
        "Por favor selecciona una opción:\n\n"
        "1️⃣ Ver productos\n"
        "2️⃣ Hablar con un asesor técnico\n"
        "3️⃣ Salir"
    )
    return menu


# --- OBTENER PRODUCTOS ---
def obtener_productos():
    conn = mysql.connector.connect(**db_config)
    cursor = conn.cursor(dictionary=True)
    cursor.execute("SELECT id, nombre, precio, stock FROM productos LIMIT 5")
    productos = cursor.fetchall()
    conn.close()
    return productos


# --- DETALLES DE UN PRODUCTO ---
def obtener_detalles_producto(id_producto):
    conn = mysql.connector.connect(**db_config)
    cursor = conn.cursor(dictionary=True)
    cursor.execute("SELECT * FROM productos WHERE id = %s", (id_producto,))
    producto = cursor.fetchone()
    conn.close()
    return producto


# --- WEBHOOK DE TWILIO ---
@app.route("/webhook", methods=["POST"])
def webhook():
    numero = request.form.get("From", "")
    mensaje = request.form.get("Body", "").strip().lower()
    respuesta = MessagingResponse()

    # Si no hay estado, asignar "inicio"
    if numero not in estados:
        estados[numero] = "inicio"
        respuesta.message(menu_principal())
        return str(respuesta)

    estado = estados[numero]

    # --- ESTADO: INICIO ---
    if estado == "inicio":
        if mensaje == "1":
            productos = obtener_productos()
            productos_temp[numero] = productos
            estados[numero] = "viendo_productos"

            texto = "🛍️ *Estos son algunos de nuestros productos:*\n\n"
            for i, p in enumerate(productos, start=1):
                texto += (
                    f"{i}. *{p['nombre']}*\n"
                    f"💵 Precio: S/ {p['precio']:.2f}\n"
                    f"📦 Stock: {p['stock']}\n\n"
                )
            texto += "👉 Escribe el *número del producto* para ver los detalles."
            respuesta.message(texto)

        elif mensaje == "2":
            respuesta.message(
                "👨‍🔧 Por favor describe brevemente tu problema. "
                "Un técnico se comunicará contigo lo antes posible."
            )
            estados[numero] = "soporte"
        elif mensaje == "3":
            respuesta.message("👋 ¡Gracias por contactarte con Grupo GAAN! Hasta pronto.")
            estados[numero] = "inicio"
        else:
            respuesta.message("❌ Opción no válida.\n\n" + menu_principal())

    # --- ESTADO: VIENDO PRODUCTOS ---
    elif estado == "viendo_productos":
        if mensaje.isdigit():
            seleccion = int(mensaje)
            productos = productos_temp.get(numero, [])
            if 1 <= seleccion <= len(productos):
                producto = productos[seleccion - 1]
                detalles = obtener_detalles_producto(producto["id"])

                texto = (
                    f"📦 *{detalles['nombre']}*\n"
                    f"💵 Precio: S/ {detalles['precio']:.2f}\n"
                    f"📦 Stock disponible: {detalles['stock']}\n\n"
                    f"📋 *Descripción:* {detalles.get('descripcion', 'Sin descripción')}\n\n"
                    "¿Deseas agregar este producto al carrito? (si/no)"
                )
                estados[numero] = f"confirmando_{detalles['id']}"
                respuesta.message(texto)
            else:
                respuesta.message("⚠️ Número no válido. Elige uno de los productos listados.")
        else:
            respuesta.message("❌ Escribe solo el *número del producto* que deseas ver.")

    # --- ESTADO: CONFIRMANDO COMPRA ---
    elif estado.startswith("confirmando_"):
        id_producto = int(estado.split("_")[1])

        if mensaje in ["si", "sí", "s"]:
            producto = obtener_detalles_producto(id_producto)
            respuesta.message(
                f"✅ Has añadido *{producto['nombre']}* al carrito.\n"
                f"💰 Precio: S/ {producto['precio']:.2f}\n\n"
                "🧾 Un asesor humano se pondrá en contacto contigo para finalizar la compra. ¡Gracias!"
            )
            estados[numero] = "inicio"

        elif mensaje == "no":
            respuesta.message("🛍️ Entendido. Puedes escribir otro número para ver otro producto.")
            estados[numero] = "viendo_productos"
        else:
            respuesta.message("❓ Por favor responde con 'si' o 'no'.")

    # --- ESTADO: SOPORTE ---
    elif estado == "soporte":
        respuesta.message(
            "🧑‍🔧 Gracias por la información. Nuestro equipo técnico se comunicará contigo pronto."
        )
        estados[numero] = "inicio"

    return str(respuesta)


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=True)
