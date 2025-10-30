from flask import Flask, request, jsonify
import requests
import os
import mysql.connector
from dotenv import load_dotenv
from datetime import datetime
import re
import json
from utils import cifrar, descifrar  

# Cargar variables desde .env
load_dotenv()

app = Flask(__name__)

# === VARIABLES DE ENTORNO ===
ACCESS_TOKEN = os.getenv("ACCESS_TOKEN")
PHONE_NUMBER_ID = os.getenv("PHONE_NUMBER_ID")
VERIFY_TOKEN = os.getenv("VERIFY_TOKEN", "gaan_verify_token")

# === CONEXIÓN BASE DE DATOS ===
def conectar_bd():
    try:
        return mysql.connector.connect(
            host="localhost",
            user="root",
            password="",
            database="gaan_bot",
            charset='utf8mb4',
            collation='utf8mb4_unicode_ci'
        )
    except Exception as e:
        print(f"❌ Error conectando a BD: {e}")
        return None

# === ESTADOS DE CONVERSACIÓN MEJORADOS ===
user_states = {}

# === PALABRAS CLAVE PARA BÚSQUEDA ===
PALABRAS_CLAVE_ASESOR = ["asesor", "humano", "persona", "9", "agente", "ejecutivo", "especialista", "consultor"]
PALABRAS_CLAVE_PREGUNTAS = ["qué", "cómo", "cuándo", "dónde", "por qué", "cuanto", "precio", "característica", "especificación", "funciona", "servicio", "garantía", "instalación"]

# Agregar estas palabras clave al inicio del código (después de las otras PALABRAS_CLAVE)
PALABRAS_CLAVE_SALUDOS = ["hola", "buenos días", "buenas tardes", "buenas noches", "hi", "hello", "saludos", "qué tal", "como estas", "buenas"]

def responder_saludo(number, cliente_id):
    """Envía mensaje de bienvenida y reinicia el estado."""
    send_message(number, "👋 ¡Hola! Bienvenido(a) a *GRUPO GAAN* 🔒\nSoluciones integrales en seguridad.")
    user_states[number] = {"estado": "menu_principal", "data": {"cliente_id": cliente_id}}
    print(f"[DEBUG] Estado reiniciado para {number} después del saludo.")
    mostrar_menu_principal(number)



# MODIFICAR la función procesar_mensaje_mejorado:
def procesar_mensaje_mejorado(number, text):
    text_lower = text.lower().strip()

    # Registrar cliente
    cliente_id = registrar_cliente(number)

    # Guardar mensaje del cliente
    guardar_conversacion(cliente_id, number, text, "cliente")

    # 🔹 SALUDO (prioridad absoluta)
    if any(palabra in text_lower for palabra in PALABRAS_CLAVE_SALUDOS):
        responder_saludo(number, cliente_id)
        print(f"[DEBUG] Saludo detectado de {number}: {text_lower}")
        return  # 🚫 Cortar flujo inmediatamente

    # 🔹 Estado inicial
    if number not in user_states:
        user_states[number] = {"estado": "menu_principal", "data": {}}
        mostrar_menu_principal(number)
        print(f"[DEBUG] Estado inicial creado para {number}")
        return

    # 🔹 Asesor humano
    if any(palabra in text_lower for palabra in PALABRAS_CLAVE_ASESOR):
        contactar_asesor_humano(number, cliente_id, text)
        return

    # 🔹 Búsqueda directa
    if len(text_lower) > 2 and not text_lower.isdigit():
        resultados = buscar_productos_texto(text_lower)
        if resultados:
            mostrar_resultados_busqueda(number, resultados, text)
            return

    # 🔹 Preguntas
    if any(palabra in text_lower for palabra in PALABRAS_CLAVE_PREGUNTAS) or "?" in text:
        responder_pregunta_inteligente(number, text_lower, cliente_id)
        return

    # 🔹 Estado conversacional
    manejar_estado_conversacion(number, text_lower, cliente_id)



# MODIFICAR la función manejar_estado_conversacion:
def manejar_estado_conversacion(number, text):
    """Maneja la lógica de estados de conversación"""
    
    # Si el usuario envía un saludo
    if any(palabra in text for palabra in PALABRAS_CLAVE_SALUDOS):
        send_message(number, "¡Hola de nuevo! 😊 ¿En qué más puedo ayudarte?")
        mostrar_menu_principal(number)
        return


    # Comandos globales (funcionan en cualquier estado)
    if text in ["0", "volver", "atrás", "menu", "inicio"]:
        user_states[number] = {"estado": "menu_principal", "data": {}}
        mostrar_menu_principal(number)
        return
        
    if text in ["00", "ayuda", "soporte", "problema", "asistencia"]:
        mostrar_asistencia_tecnica(number)
        return
        
    # Si es saludo en medio de otra conversación, responder amablemente
    if any(palabra in text for palabra in PALABRAS_CLAVE_SALUDOS):
        send_message(number, "¡Hola de nuevo! 😊 ¿En qué más puedo ayudarte?")
        # Mantener el estado actual pero mostrar opciones disponibles
        estado_actual = user_states[number]["estado"]
        mostrar_opciones_actuales(number, estado_actual)
        return

    # Obtener estado actual
    estado_actual = user_states.get(number, {}).get("estado", "menu_principal")
    
    # Mapeo de estados
    estados = {
        "menu_principal": manejar_menu_principal,
        "categorias": manejar_categorias,
        "subcategorias": manejar_subcategorias,
        "productos": manejar_productos,
        "seleccion_producto": manejar_seleccion_producto,
        "haciendo_pregunta": manejar_pregunta_producto,
        "asistencia_tecnica": manejar_asistencia_tecnica,
        "resultados_busqueda": manejar_resultados_busqueda
    }
    
    if estado_actual in estados:
        estados[estado_actual](number, text)
    else:
        # Estado no reconocido, reiniciar
        user_states[number] = {"estado": "menu_principal", "data": {}}
        mostrar_menu_principal(number)

# AGREGAR esta función auxiliar:
def mostrar_opciones_actuales(number, estado_actual):
    """Muestra las opciones disponibles según el estado actual"""
    if estado_actual == "menu_principal":
        mostrar_menu_principal(number)
    elif estado_actual == "categorias":
        categoria = user_states[number]["data"]["categoria"]
        mostrar_categorias(number, categoria)
    elif estado_actual == "productos":
        subcategoria_id = user_states[number]["data"]["subcategoria_id"]
        mostrar_productos(number, subcategoria_id)
    elif estado_actual == "seleccion_producto":
        producto = user_states[number]["data"]["producto_seleccionado"]
        mostrar_detalle_producto(number, producto)
    else:
        mostrar_menu_principal(number)

# MEJORAR la función manejar_menu_principal para ser más inteligente:
def manejar_menu_principal(number, text):
    # Si es saludo, responder con calidez y mostrar menú
    if any(palabra in text.lower() for palabra in PALABRAS_CLAVE_SALUDOS):
        mensaje = (
            "¡Hola de nuevo! 😊\n\n"
            "En *Grupo GAAN* estamos encantados de ayudarte.\n"
            "¿En qué podemos colaborar contigo hoy?\n"
            "Debajo veras los servicos muestros servicios que te ofrecemos"
        )
        send_message(number, mensaje)
        mostrar_menu_principal(number)
        return
        
    opciones = {
        "1": "video vigilancia",
        "2": "alarmas incendios", 
        "3": "gabinetes",
        "video": "video vigilancia", "vigilancia": "video vigilancia", "camara": "video vigilancia", "cámaras": "video vigilancia", "camera": "video vigilancia",
        "alarma": "alarmas incendios", "incendio": "alarmas incendios", "fuego": "alarmas incendios", "detector": "alarmas incendios", "humo": "alarmas incendios",
        "gabinete": "gabinetes", "rack": "gabinetes", "gabinetes": "gabinetes", "organizador": "gabinetes", "estante": "gabinetes"
    }
    
    if text in opciones:
        categoria = opciones[text]
        user_states[number] = {"estado": "categorias", "data": {"categoria": categoria}}
        mostrar_categorias(number, categoria)
    elif text == "00":
        mostrar_asistencia_tecnica(number)
    elif text == "9":
        contactar_asesor_humano(number, user_states[number]["data"].get("cliente_id"), "Menú principal")
        
    
    # Evitar error si el texto es un saludo
    if any(palabra in text for palabra in PALABRAS_CLAVE_SALUDOS):
        send_message(number, "👋 ¡Hola! Puedes elegir una de las siguientes opciones:")
        mostrar_menu_principal(number)
        return


# === FUNCIONES DE BASE DE DATOS ===
def guardar_conversacion(cliente_id, number, mensaje, tipo):
    """Guarda la conversación en la base de datos - Versión corregida"""
    conn = conectar_bd()
    if not conn:
        return
        
    cursor = conn.cursor()
    
    try:
        # Usar la estructura REAL de la tabla (estado en lugar de estado_conversacion)
        cursor.execute("""
            INSERT INTO conversaciones (numero_telefono, ultimo_mensaje, estado, created_at, updated_at)
            VALUES (%s, %s, 'activa', %s, %s)
            ON DUPLICATE KEY UPDATE ultimo_mensaje = %s, updated_at = %s
        """, (number, mensaje, datetime.now(), datetime.now(), mensaje, datetime.now()))
        
        conn.commit()
        print(f"✅ Conversación guardada: {mensaje[:50]}...")
        
    except Exception as e:
        print("❌ Error al guardar conversación:", e)
    finally:
        cursor.close()
        conn.close()

def registrar_cliente(number):
    """Registra cliente - versión corregida"""
    conn = conectar_bd()
    if not conn:
        return None
        
    cursor = conn.cursor()
    
    try:
        cursor.execute("SELECT id FROM clientes WHERE numero_telefono = %s", (number,))
        resultado = cursor.fetchone()
        
        if resultado:
            cliente_id = resultado[0]
            # Actualizar última actividad
            cursor.execute("UPDATE clientes SET updated_at = %s WHERE id = %s", 
                         (datetime.now(), cliente_id))
            print(f"✅ Cliente existente actualizado: {number}")
        else:
            # Insertar nuevo cliente
            cursor.execute("""
                INSERT INTO clientes (numero_telefono, nombre, created_at, updated_at) 
                VALUES (%s, %s, %s, %s)
            """, (number, "Cliente WhatsApp", datetime.now(), datetime.now()))
            cliente_id = cursor.lastrowid
            print(f"✅ Nuevo cliente registrado: {number}")
        
        conn.commit()
        return cliente_id
        
    except Exception as e:
        print("❌ Error al registrar cliente:", e)
        return None
    finally:
        cursor.close()
        conn.close()

# --- RUTA DEL WEBHOOK MEJORADA ---
@app.route("/webhook", methods=["GET", "POST"])
def webhook():
    if request.method == "GET":
        verify_token = request.args.get("hub.verify_token")
        challenge = request.args.get("hub.challenge")
        mode = request.args.get("hub.mode")

        if mode == "subscribe" and verify_token == VERIFY_TOKEN:
            print("✅ Webhook verificado correctamente.")
            return challenge, 200
        else:
            return "❌ Token de verificación inválido.", 403

    elif request.method == "POST":
        try:
            data = request.get_json()
            print("📩 Webhook recibido")

            entry = data["entry"][0]["changes"][0]["value"]
            
            if "messages" in entry:
                message = entry["messages"][0]
                
                if message["type"] == "text":
                    number = message["from"]
                    text = message["text"]["body"].strip()
                    print(f"💬 Mensaje de {number}: {text}")

                    procesar_mensaje_mejorado(number, text)
                else:
                    if "from" in message:
                        send_message(message["from"], "🤖 Por ahora solo puedo procesar mensajes de texto.")
                        
            elif "statuses" in entry:
                print("📊 Status update ignorado")
                
            else:
                print("ℹ️ Notificación sin mensajes nuevos")

        except Exception as e:
            print("❌ Error al procesar el webhook:", e)
            return "ERROR", 500

        return "EVENT_RECEIVED", 200

# --- PROCESADOR DE MENSAJES MEJORADO ---
def procesar_mensaje_mejorado(number, text):
    text_lower = text.lower().strip()
    
    # Registrar cliente primero
    cliente_id = registrar_cliente(number)
    
    # Guardar mensaje del cliente
    guardar_conversacion(cliente_id, number, text, "cliente")
    
    # 1. PRIORIDAD: Solicitud de asesor humano
    if any(palabra in text_lower for palabra in PALABRAS_CLAVE_ASESOR):
        contactar_asesor_humano(number, cliente_id, text)
        return
        
    # 2. BÚSQUEDA DIRECTA EN PRODUCTOS (si el usuario escribe algo específico)
    if len(text_lower) > 2 and not text_lower.isdigit():
        resultados = buscar_productos_texto(text_lower)
        if resultados:
            mostrar_resultados_busqueda(number, resultados, text)
            return
    
    # 3. PREGUNTAS ESPECÍFICAS
    if any(palabra in text_lower for palabra in PALABRAS_CLAVE_PREGUNTAS) or "?" in text:
        responder_pregunta_inteligente(number, text_lower, cliente_id)
        return

    # 4. NAVEGACIÓN POR ESTADOS
    manejar_estado_conversacion(number, text_lower, cliente_id)

def manejar_estado_conversacion(number, text, cliente_id):
    """Maneja la lógica de estados de conversación"""
    
    # Comandos globales
    if text in ["0", "volver", "atrás", "menu", "inicio"]:
        user_states[number] = {"estado": "menu_principal", "data": {}}
        mostrar_menu_principal(number)
        return
        
    if text in ["00", "ayuda", "soporte", "problema", "asistencia"]:
        mostrar_asistencia_tecnica(number)
        return

    # Obtener estado actual
    estado_actual = user_states.get(number, {}).get("estado", "menu_principal")
    
    # Mapeo de estados
    estados = {
        "menu_principal": manejar_menu_principal,
        "categorias": manejar_categorias,
        "subcategorias": manejar_subcategorias,
        "productos": manejar_productos,
        "seleccion_producto": manejar_seleccion_producto,
        "haciendo_pregunta": manejar_pregunta_producto,
        "asistencia_tecnica": manejar_asistencia_tecnica,
        "resultados_busqueda": manejar_resultados_busqueda
    }
    
    if estado_actual in estados:
        estados[estado_actual](number, text)
    else:
        # Estado no reconocido, reiniciar
        user_states[number] = {"estado": "menu_principal", "data": {}}
        mostrar_menu_principal(number)

# --- BÚSQUEDA INTELIGENTE EN PRODUCTOS ---
def buscar_productos_texto(texto_busqueda):
    """Busca productos por nombre, descripción o características"""
    conn = conectar_bd()
    if not conn:
        return []
        
    cursor = conn.cursor(dictionary=True)
    
    try:
        # Buscar en nombre, descripción y características
        query = """
            SELECT p.*, s.nombre as subcategoria, c.nombre as categoria
            FROM productos p
            JOIN subcategorias s ON p.subcategoria_id = s.id
            JOIN categorias c ON s.categoria_id = c.id
            WHERE p.estado = 'active' 
            AND (p.nombre LIKE %s OR p.descripcion LIKE %s)
            ORDER BY 
                CASE 
                    WHEN p.nombre LIKE %s THEN 1
                    WHEN p.descripcion LIKE %s THEN 2
                    ELSE 3
                END,
                p.destacado DESC,
                p.nombre
            LIMIT 6
        """
        
        termino_busqueda = f"%{texto_busqueda}%"
        cursor.execute(query, (termino_busqueda, termino_busqueda, termino_busqueda, termino_busqueda))
        resultados = cursor.fetchall()
        
        return resultados
        
    except Exception as e:
        print(f"❌ Error en búsqueda: {e}")
        return []
    finally:
        cursor.close()
        conn.close()

def mostrar_resultados_busqueda(number, resultados, termino_busqueda):
    """Muestra resultados de búsqueda al usuario"""
    
    if len(resultados) == 1:
        # Solo un resultado, mostrar directamente
        producto = resultados[0]
        user_states[number] = {
            "estado": "seleccion_producto", 
            "data": {
                "producto_seleccionado": producto,
                "cliente_id": registrar_cliente(number),
                "categoria_nombre": producto['categoria'],
                "subcategoria_nombre": producto['subcategoria']
            }
        }
        mostrar_detalle_producto(number, producto)
        return
    
    # Múltiples resultados
    mensaje = f"🔍 *Resultados para \"{termino_busqueda}\":*\n\n"
    
    for i, producto in enumerate(resultados, 1):
        precio = f"S/ {producto['precio']}"
        if producto['precio_original'] and producto['precio_original'] > producto['precio']:
            precio = f"~~S/ {producto['precio_original']}~~ *S/ {producto['precio']}*"
            
        mensaje += f"{i}️⃣ *{producto['nombre']}*\n"
        mensaje += f"   💵 {precio} | 📂 {producto['categoria']}\n"
        
        # Descripción corta
        if producto['descripcion']:
            desc = producto['descripcion'][:50] + "..." if len(producto['descripcion']) > 50 else producto['descripcion']
            mensaje += f"   📝 {desc}\n"
            
        mensaje += "\n"
    
    mensaje += "🔢 *Escribe el número para ver detalles*\n"
    mensaje += "0️⃣ *🔙 Volver al menú principal*\n"
    mensaje += "9️⃣ *👨‍💼 ¿No encuentras lo que buscas? Habla con asesor*"
    
    send_message(number, mensaje)
    user_states[number] = {
        "estado": "resultados_busqueda",
        "data": {
            "resultados": resultados,
            "termino_busqueda": termino_busqueda,
            "cliente_id": registrar_cliente(number)
        }
    }

def manejar_resultados_busqueda(number, text):
    """Maneja la selección de resultados de búsqueda"""
    if text == "0":
        user_states[number] = {"estado": "menu_principal", "data": {}}
        mostrar_menu_principal(number)
        return
    elif text == "9":
        contactar_asesor_humano(number, user_states[number]["data"].get("cliente_id"), "Búsqueda sin resultados")
        return
        
    try:
        opcion = int(text) - 1
        resultados = user_states[number]["data"]["resultados"]
        
        if 0 <= opcion < len(resultados):
            producto = resultados[opcion]
            user_states[number] = {
                "estado": "seleccion_producto", 
                "data": {
                    "producto_seleccionado": producto,
                    "cliente_id": registrar_cliente(number),
                    "categoria_nombre": producto['categoria'],
                    "subcategoria_nombre": producto['subcategoria']
                }
            }
            mostrar_detalle_producto(number, producto)
        else:
            send_message(number, "❌ Número de producto no válido.")
    except:
        send_message(number, "❌ Por favor ingresa solo el número del producto.")

# --- MENÚ PRINCIPAL MEJORADO ---
def mostrar_menu_principal(number):
    menu = """
🛍️ *BIENVENIDO A GRUPO GAAN* 🔒
_Soluciones integrales en seguridad_

*¿En qué te puedo ayudar hoy?*

📁 *EXPLORAR PRODUCTOS:*
1️⃣ 📹 VIDEO VIGILANCIA
2️⃣ 🔥 ALARMAS INCENDIOS  
3️⃣ 📦 GABINETES Y RACKS

🔍 *BÚSQUEDA RÁPIDA:*
   _Escribe directamente lo que buscas:_
   Ej: "cámara wifi", "dvr 8ch", "alarma humo"

🛠️ *SOPORTE Y AYUDA:*
9️⃣ 👨‍💼 HABLAR CON ASESOR HUMANO
00️⃣ 🛠️ ASISTENCIA TÉCNICA

0️⃣ 🔄 VOLVER AL MENÚ (en cualquier momento)

_Escribe el *número* o *palabra clave*:_
"""
    send_message(number, menu)
    user_states[number] = {"estado": "menu_principal", "data": {}}

# --- SISTEMA DE CATEGORÍAS Y PRODUCTOS ---
def mostrar_categorias(number, categoria_nombre):
    """Muestra las categorías disponibles"""
    conn = conectar_bd()
    if not conn:
        send_message(number, "❌ Error de conexión. Intenta nuevamente.")
        return
        
    cursor = conn.cursor(dictionary=True)
    
    try:
        # Buscar categoría por nombre
        cursor.execute("SELECT id, nombre, descripcion FROM categorias WHERE nombre LIKE %s AND estado = 'active'", 
                       (f"%{categoria_nombre}%",))
        categorias = cursor.fetchall()
        
        if categorias:
            categoria = categorias[0]
            user_states[number]["data"]["categoria_id"] = categoria["id"]
            user_states[number]["data"]["categoria_nombre"] = categoria["nombre"]
            
            # Obtener subcategorías
            cursor.execute("""
                SELECT id, nombre, descripcion FROM subcategorias 
                WHERE categoria_id = %s AND estado = 'active' 
                ORDER BY orden
            """, (categoria["id"],))
            subcategorias = cursor.fetchall()
            
            if subcategorias:
                menu = f"📹 *{categoria['nombre'].upper()}*\n"
                if categoria['descripcion']:
                    menu += f"_{categoria['descripcion']}_\n\n"
                
                menu += "*Elige una subcategoría:*\n\n"
                
                for i, sub in enumerate(subcategorias, 1):
                    menu += f"{i}️⃣ *{sub['nombre']}*\n"
                    if sub['descripcion']:
                        menu += f"   📝 {sub['descripcion']}\n"
                    menu += "\n"
                
                menu += "0️⃣ *🔙 VOLVER AL MENÚ PRINCIPAL*\n"
                menu += "9️⃣ *👨‍💼 HABLAR CON ASESOR*"
                
                send_message(number, menu)
                user_states[number]["data"]["subcategorias"] = subcategorias
                user_states[number]["estado"] = "subcategorias"
            else:
                send_message(number, "❌ No hay subcategorías disponibles en este momento.")
                mostrar_menu_principal(number)
        else:
            send_message(number, "❌ Categoría no encontrada.")
            mostrar_menu_principal(number)
            
    except Exception as e:
        print(f"❌ Error mostrando categorías: {e}")
        send_message(number, "❌ Error al cargar categorías. Intenta nuevamente.")
    finally:
        cursor.close()
        conn.close()

def manejar_categorias(number, text):
    """Maneja la selección de categorías"""
    if text == "0":
        mostrar_menu_principal(number)
        return
    elif text == "9":
        contactar_asesor_humano(number, user_states[number]["data"].get("cliente_id"))
        return
        
    try:
        opcion = int(text) - 1
        subcategorias = user_states[number]["data"]["subcategorias"]
        
        if 0 <= opcion < len(subcategorias):
            subcategoria = subcategorias[opcion]
            user_states[number]["data"]["subcategoria_id"] = subcategoria["id"]
            user_states[number]["data"]["subcategoria_nombre"] = subcategoria["nombre"]
            user_states[number]["estado"] = "productos"
            mostrar_productos(number, subcategoria["id"])
        else:
            send_message(number, "❌ Número no válido. Por favor selecciona una opción de la lista.")
    except:
        send_message(number, "❌ Por favor ingresa solo el número de la opción.")

def manejar_subcategorias(number, text):
    """Maneja subcategorías (misma lógica que categorías)"""
    manejar_categorias(number, text)

def mostrar_productos(number, subcategoria_id):
    """Muestra productos de una subcategoría"""
    conn = conectar_bd()
    if not conn:
        send_message(number, "❌ Error de conexión. Intenta nuevamente.")
        return
        
    cursor = conn.cursor(dictionary=True)
    
    try:
        cursor.execute("""
            SELECT id, nombre, descripcion, precio, precio_original, imagen_url, stock
            FROM productos 
            WHERE subcategoria_id = %s AND estado = 'active' 
            ORDER BY destacado DESC, nombre
            LIMIT 8
        """, (subcategoria_id,))
        productos = cursor.fetchall()
        
        if productos:
            categoria_nombre = user_states[number]["data"]["categoria_nombre"]
            subcategoria_nombre = user_states[number]["data"]["subcategoria_nombre"]
            
            menu = f"🛒 *{categoria_nombre} - {subcategoria_nombre}*\n\n"
            menu += "*Productos disponibles:*\n\n"
            
            for i, producto in enumerate(productos, 1):
                precio = f"S/ {producto['precio']}"
                if producto['precio_original'] and producto['precio_original'] > producto['precio']:
                    precio = f"~~S/ {producto['precio_original']}~~ *S/ {producto['precio']}* 🔥"
                
                menu += f"{i}️⃣ *{producto['nombre']}*\n"
                menu += f"   💵 {precio}\n"
                
                if producto['descripcion']:
                    desc = producto['descripcion'][:60] + "..." if len(producto['descripcion']) > 60 else producto['descripcion']
                    menu += f"   📝 {desc}\n"
                
                if producto['stock'] < 5 and producto['stock'] > 0:
                    menu += f"   ⚠️ *Quedan {producto['stock']} unidades*\n"
                elif producto['stock'] == 0:
                    menu += f"   ❌ *Agotado*\n"
                    
                menu += "\n"
            
            menu += "🔢 *Escribe el número del producto para ver detalles*\n"
            menu += "0️⃣ *🔙 VOLVER A SUBCATEGORÍAS*\n"
            menu += "9️⃣ *👨‍💼 CONSULTAR CON ASESOR*"
            
            send_message(number, menu)
            user_states[number]["data"]["productos"] = productos
            user_states[number]["estado"] = "productos"
        else:
            send_message(number, "❌ No hay productos disponibles en esta categoría en este momento.")
            user_states[number]["estado"] = "subcategorias"
            
    except Exception as e:
        print(f"❌ Error mostrando productos: {e}")
        send_message(number, "❌ Error al cargar productos. Intenta nuevamente.")
    finally:
        cursor.close()
        conn.close()

def manejar_productos(number, text):
    """Maneja la selección de productos"""
    if text == "0":
        user_states[number]["estado"] = "subcategorias"
        mostrar_categorias(number, user_states[number]["data"]["categoria"])
        return
    elif text == "9":
        contactar_asesor_humano(number, user_states[number]["data"].get("cliente_id"))
        return
        
    try:
        opcion = int(text) - 1
        productos = user_states[number]["data"]["productos"]
        
        if 0 <= opcion < len(productos):
            producto = productos[opcion]
            user_states[number]["estado"] = "seleccion_producto"
            user_states[number]["data"]["producto_seleccionado"] = producto
            mostrar_detalle_producto(number, producto)
        else:
            send_message(number, "❌ Número de producto no válido.")
    except:
        send_message(number, "❌ Por favor ingresa solo el número del producto.")

def mostrar_detalle_producto(number, producto):
    """Muestra detalle completo de un producto"""
    mensaje = f"🎯 *{producto['nombre']}*\n\n"
    
    # Precio
    if producto.get('precio_original') and producto['precio_original'] > producto['precio']:
        mensaje += f"💵 *Precio:* ~~S/ {producto['precio_original']}~~ *S/ {producto['precio']}* 🔥\n"
    else:
        mensaje += f"💵 *Precio:* S/ {producto['precio']}\n"
    
    # Stock
    if producto['stock'] > 10:
        mensaje += f"📦 *Stock:* Disponible ✅\n"
    elif producto['stock'] > 0:
        mensaje += f"📦 *Stock:* Solo {producto['stock']} unidades ⚠️\n"
    else:
        mensaje += f"📦 *Stock:* Agotado ❌\n"
    
    # Descripción
    if producto['descripcion']:
        mensaje += f"📋 *Descripción:* {producto['descripcion']}\n"
    
    mensaje += "\n*¿Qué te gustaría hacer?*\n\n"
    mensaje += "1️⃣ *🛒 COMPRAR ESTE PRODUCTO*\n"
    mensaje += "2️⃣ *❓ HACER UNA PREGUNTA*\n"
    mensaje += "3️⃣ *👨‍💼 HABLAR CON ASESOR*\n"
    mensaje += "0️⃣ *🔙 VOLVER A PRODUCTOS*"
    
    send_message(number, mensaje)

def manejar_seleccion_producto(number, text):
    """Maneja las opciones de producto seleccionado"""
    if text == "0":
        user_states[number]["estado"] = "productos"
        mostrar_productos(number, user_states[number]["data"]["subcategoria_id"])
    elif text in ["1", "comprar", "quiero", "deseo"]:
        producto = user_states[number]["data"]["producto_seleccionado"]
        iniciar_proceso_compra(number, producto)
    elif text in ["2", "pregunta", "consultar", "info"]:
        send_message(number, "❓ *¿Qué te gustaría saber sobre este producto?*\n\nEscribe tu pregunta y te ayudaré con la información disponible.")
        user_states[number]["estado"] = "haciendo_pregunta"
    elif text in ["3", "asesor", "humano"]:
        contactar_asesor_humano(number, user_states[number]["data"].get("cliente_id"))
    else:
        # Si es texto, asumimos que es una pregunta
        responder_pregunta_producto(number, text)
        user_states[number]["estado"] = "seleccion_producto"

def manejar_pregunta_producto(number, text):
    """Maneja preguntas sobre productos"""
    producto = user_states[number]["data"]["producto_seleccionado"]
    
    send_message(number, f"❓ *Pregunta sobre {producto['nombre']}:*\n'{text}'\n\nPara información técnica detallada sobre este producto, te recomiendo hablar con nuestro *asesor especializado* quien podrá resolver todas tus dudas específicas.\n\nEscribe *'3'* para conectar con un especialista.")
    
    # Volver al estado de selección de producto
    user_states[number]["estado"] = "seleccion_producto"

# --- SISTEMA DE ASISTENCIA TÉCNICA ---
def mostrar_asistencia_tecnica(number):
    menu = """
🛠️ *CENTRO DE ASISTENCIA TÉCNICA*

¿Qué tipo de ayuda necesitas?

1️⃣ ❓ _Problemas con producto existente_
2️⃣ 🔧 _Soporte de instalación_ 
3️⃣ 📋 _Consultas técnicas generales_
4️⃣ 🚨 _Reportar fallas o garantías_
5️⃣ 💬 _Contactar servicio técnico_

9️⃣ 👨‍💼 _HABLAR CON ESPECIALISTA TÉCNICO_
0️⃣ 🔙 _VOLVER AL MENÚ PRINCIPAL_

_Escribe el número de tu consulta:_
"""
    send_message(number, menu)
    user_states[number] = {"estado": "asistencia_tecnica", "data": {}}

def manejar_asistencia_tecnica(number, text):
    opciones_asistencia = {
        "1": "problemas_producto",
        "2": "soporte_instalacion", 
        "3": "consultas_tecnicas",
        "4": "reportar_fallas",
        "5": "contactar_servicio"
    }
    
    if text in opciones_asistencia:
        tipo_consulta = opciones_asistencia[text]
        enviar_a_tecnico_especializado(number, tipo_consulta)
    elif text == "9":
        contactar_asesor_humano(number, user_states[number]["data"].get("cliente_id"), "Asistencia Técnica")
    elif text == "0":
        mostrar_menu_principal(number)
    else:
        send_message(number, "❌ Por favor selecciona una opción válida del menú de asistencia.")
        mostrar_asistencia_tecnica(number)

def enviar_a_tecnico_especializado(number, tipo_consulta):
    tipos = {
        "problemas_producto": "problemas con producto existente",
        "soporte_instalacion": "soporte de instalación",
        "consultas_tecnicas": "consultas técnicas generales", 
        "reportar_fallas": "reportar fallas o garantías",
        "contactar_servicio": "contactar servicio técnico"
    }
    
    mensaje = f"""
🔧 *SOLICITUD DE ASISTENCIA TÉCNICA*

✅ *Tu solicitud ha sido recibida:*
   *Tipo:* {tipos[tipo_consulta]}
   *Especialista:* Técnico especializado
   *Tiempo de respuesta:* 2-3 minutos

📞 *Un técnico especializado se contactará contigo* para:
   • Diagnosticar el problema
   • Brindar solución paso a paso  
   • Coordinar soporte remoto o visita
   • Gestionar garantías si aplica

*Mientras esperas, prepara:*
• Modelo del equipo (si aplica)
• Descripción detallada del problema
• Fotos o videos (si es posible)

¡Gracias por confiar en nuestro soporte técnico! 🛠️
"""
    send_message(number, mensaje)
    
    # Notificar al sistema técnico
    print(f"🚨 SOLICITUD TÉCNICA - Cliente: {number}, Tipo: {tipos[tipo_consulta]}")
    
    user_states[number] = {"estado": "menu_principal", "data": {}}

# --- SISTEMA DE PREGUNTAS INTELIGENTE ---
def responder_pregunta_inteligente(number, pregunta, cliente_id):
    """Sistema mejorado de respuestas automáticas"""
    
    # Base de conocimiento expandida
    base_conocimiento = {
        "horario": {
            "respuesta": "🕒 *Horarios de atención:*\n*Lunes a Viernes:* 8:00 AM - 6:00 PM\n*Sábados:* 9:00 AM - 1:00 PM\n*Domingos:* Cerrado\n*Festivos:* Consultar",
            "palabras": ["horario", "hora", "atienden", "abren", "cierra", "atención"]
        },
        "ubicacion": {
            "respuesta": "📍 *Nuestra ubicación:*\nAv. Ejemplo 123, Lima, Perú\n📞 *Teléfono:* (01) 123-4567\n🗺️ *Referencia:* A 2 cuadras del metro",
            "palabras": ["ubicacion", "direccion", "local", "tienda", "donde", "dirección"]
        },
        "envio": {
            "respuesta": "🚚 *Política de envíos:*\n• *Lima Metropolitana:* S/ 15-25 (24-48h)\n• *Provincias:* Cotizar según destino\n• *Instalación:* Incluida en Lima (productos seleccionados)\n• *Recojo en tienda:* Gratis",
            "palabras": ["envio", "envíos", "entrega", "domicilio", "llegar", "shipping", "delivery"]
        },
        "pago": {
            "respuesta": "💳 *Medios de pago aceptados:*\n• 💰 Efectivo\n• 📲 Yape / Plin\n• 🏦 Transferencia bancaria\n• 💳 Tarjetas crédito/débito\n• 📝 Facturación empresarial",
            "palabras": ["pago", "pagamos", "tarjeta", "efectivo", "yape", "plin", "transferencia"]
        },
        "garantia": {
            "respuesta": "🛡️ *Política de garantías:*\n• *Productos:* 1 año\n• *Instalación:* 6 meses\n• *Soporte técnico:* Permanente\n• *Cobertura:* Defectos de fabricación",
            "palabras": ["garantia", "garantía", "falla", "defecto", "reparación", "servicio tecnico"]
        }
    }
    
    # Buscar coincidencia inteligente
    for tema, info in base_conocimiento.items():
        if any(palabra in pregunta for palabra in info["palabras"]):
            send_message(number, info["respuesta"])
            send_message(number, "¿Esta información responde tu pregunta? Si necesitas más detalles, escribe '9' para hablar con un asesor.")
            return
    
    # Si no encuentra respuesta
    send_message(number, f"❓ *He recibido tu pregunta:*\n\"{pregunta}\"\n\n🤖 *Mi respuesta:*\nPara consultas específicas sobre productos, precios, disponibilidad o información técnica detallada, te recomiendo hablar con nuestro *asesor humano especializado* quien podrá darte información exacta y personalizada.\n\nEscribe *'9'* para conectar inmediatamente con un especialista.")
    
    # Aprender de la pregunta
    guardar_pregunta_aprendizaje(cliente_id, number, pregunta)

def guardar_pregunta_aprendizaje(cliente_id, number, pregunta):
    """Guardar preguntas para mejorar la IA"""
    conn = conectar_bd()
    if not conn:
        return
        
    cursor = conn.cursor()
    
    try:
        # Crear tabla si no existe
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS preguntas_aprendizaje (
                id INT AUTO_INCREMENT PRIMARY KEY,
                cliente_id INT,
                numero_telefono VARCHAR(20),
                pregunta TEXT,
                respondida BOOLEAN DEFAULT FALSE,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (cliente_id) REFERENCES clientes(id)
            )
        """)
        
        cursor.execute("""
            INSERT INTO preguntas_aprendizaje (cliente_id, numero_telefono, pregunta)
            VALUES (%s, %s, %s)
        """, (cliente_id, number, pregunta))
        
        conn.commit()
        print(f"📚 Pregunta guardada para aprendizaje: {pregunta}")
        
    except Exception as e:
        print(f"❌ Error guardando pregunta: {e}")
    finally:
        cursor.close()
        conn.close()

# --- ASESOR HUMANO MEJORADO ---
def contactar_asesor_humano(number, cliente_id, contexto="General"):
    """Sistema mejorado de conexión con asesor"""
    
    categoria_actual = user_states.get(number, {}).get("data", {}).get("categoria_nombre", "General")
    producto_actual = user_states.get(number, {}).get("data", {}).get("producto_seleccionado", {})
    
    mensaje = f"""
📞 *CONECTANDO CON ESPECIALISTA*

✅ *Solicitud recibida correctamente*

👨‍💼 *Área especializada:* {categoria_actual}
🎯 *Contexto:* {contexto}
⏰ *Tiempo de respuesta:* 1-2 minutos

*Tu especialista te ayudará con:*
• Información técnica detallada
• Cotizaciones personalizadas
• Asesoría en instalación
• Descuentos exclusivos
• Soporte post-venta

📋 *Recomendación:*
Mientras esperas, prepara tus preguntas específicas o detalles de tu proyecto para una atención más rápida.

*Un especialista se contactará contigo inmediatamente!* 🚀
"""
    send_message(number, mensaje)
    
    # Notificación detallada al sistema
    notificar_solicitud_asesor_mejorada(number, cliente_id, categoria_actual, contexto, producto_actual)
    
    # Reiniciar estado
    user_states[number] = {"estado": "menu_principal", "data": {}}

def notificar_solicitud_asesor_mejorada(number, cliente_id, categoria, contexto, producto):
    """Notificación mejorada para asesores"""
    print(f"👨‍💼 SOLICITUD ASESOR MEJORADA")
    print(f"   📱 Cliente: {number}")
    print(f"   🎯 Categoría: {categoria}")
    print(f"   📋 Contexto: {contexto}")
    if producto:
        print(f"   🛒 Producto: {producto.get('nombre', 'N/A')}")
    print(f"   👤 Cliente ID: {cliente_id}")
    print(f"   ⏰ Hora: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")

# --- PROCESO DE COMPRA ---
def iniciar_proceso_compra(number, producto):
    """Guarda pedido usando TU estructura real de tabla pedidos"""
    conn = conectar_bd()
    if not conn:
        send_message(number, "Error de conexión.")
        return

    cursor = conn.cursor()

    try:
        # 1. OBTENER cliente_id
        cursor.execute("SELECT id FROM clientes WHERE numero_telefono = %s", (number,))
        resultado = cursor.fetchone()
        if not resultado:
            send_message(number, "Regístrate primero.")
            return
        cliente_id = resultado[0]

        # 2. Generar número de pedido único
        cursor.execute("SELECT COUNT(*) FROM pedidos")
        count = cursor.fetchone()[0]
        numero_pedido = f"GAAN{str(count + 1).zfill(5)}"  # Ej: GAAN00001

        # 3. INSERTAR PEDIDO (con tus columnas exactas)
        cursor.execute("""
            INSERT INTO pedidos 
            (numero_pedido, cliente_id, numero_telefono, estado, total, 
             metodo_pago, direccion_entrega, notas, created_at, updated_at)
            VALUES (%s, %s, %s, 'pendiente', %s, '', '', '', NOW(), NOW())
        """, (numero_pedido, cliente_id, number, producto['precio']))

        pedido_id = cursor.lastrowid
        conn.commit()

        print(f"[ÉXITO] PEDIDO #{numero_pedido} GUARDADO (ID: {pedido_id})")

        # 4. MENSAJE AL CLIENTE
        mensaje = f"""*¡TU PEDIDO FUE REGISTRADO!*

*Número de pedido:* {numero_pedido}
*Producto:* {producto['nombre']}
*Total:* S/ {producto['precio']}

*Estado:* Pendiente de confirmación

Un asesor te contactará en 2-3 minutos para:
• Confirmar stock
• Coordinar pago y envío

*Mientras, escribe 0 para volver al menú.*

¡Gracias por elegir *GRUPO GAAN*!"""

        send_message(number, mensaje)

    except Exception as e:
        print(f"[ERROR] {e}")
        conn.rollback()
        send_message(number, "Error al guardar el pedido. Intenta de nuevo.")
    finally:
        cursor.close()
        conn.close()

    user_states[number] = {"estado": "menu_principal", "data": {}}
    
    mensaje = f"""🛒 *¡EXCELENTE ELECCIÓN!*

*Resumen de tu selección:*
📦 *Producto:* {producto['nombre']}
💵 *Precio:* S/ {producto['precio']}

📞 *PROCESO DE COMPRA INICIADO*

✅ *Un asesor humano especializado se contactará contigo en los próximos 2-3 minutos* para:
   • Confirmar disponibilidad exacta
   • Coordinar forma de pago
   • Gestionar envío o recojo
   • Resolver todas tus dudas

⏰ *Tiempo de respuesta:* 2-3 minutos
👨‍💼 *Serás atendido por:* Especialista en {user_states[number]["data"]["categoria_nombre"]}

*Mientras esperas, puedes:*
• Seguir explorando productos (escribe '0')
• Preparar tus preguntas específicas
• Revisar más opciones en la misma categoría

¡Gracias por confiar en *GRUPO GAAN*! 🛡️"""
    
    send_message(number, mensaje)
    
    # Notificar al sistema
    print(f"🚨 SOLICITUD DE COMPRA - Cliente: {number}, Producto: {producto['nombre']}")
    
    # Volver al menú principal después de 3 segundos
    user_states[number] = {"estado": "menu_principal", "data": {}}

def responder_pregunta_producto(number, text):
    """Respuesta a preguntas sobre producto específico"""
    producto = user_states[number]["data"]["producto_seleccionado"]
    
    send_message(number, f"❓ *Pregunta sobre {producto['nombre']}:*\n'{text}'\n\nPara información técnica detallada sobre este producto, te recomiendo hablar con nuestro *asesor especializado* quien podrá resolver todas tus dudas específicas.\n\nEscribe *'3'* para conectar con un especialista.")

# --- FUNCIÓN DE ENVÍO DE MENSAJES ---
def send_message(to, message):
    """Función de envío mejorada con manejo de errores"""
    url = f"https://graph.facebook.com/v22.0/{PHONE_NUMBER_ID}/messages"
    headers = {
        "Authorization": f"Bearer {ACCESS_TOKEN}",
        "Content-Type": "application/json"
    }

    body = {
        "messaging_product": "whatsapp",
        "to": to,
        "type": "text",
        "text": {"body": message}
    }

    try:
        response = requests.post(url, headers=headers, json=body, timeout=10)
        if response.status_code == 200:
            print(f"✅ Mensaje enviado a {to}")
        else:
            print(f"❌ Error enviando mensaje: {response.status_code} - {response.text}")
    except Exception as e:
        print(f"❌ Error de conexión: {e}")

# --- INICIALIZACIÓN MEJORADA ---
if __name__ == "__main__":
    print("🚀 BOT GRUPO GAAN - VERSIÓN COMPLETA")
    print("📍 Webhook: http://0.0.0.0:5000/webhook")
    print("🔧 Características implementadas:")
    print("   ✅ Búsqueda inteligente en productos")
    print("   ✅ Asistencia técnica especializada") 
    print("   ✅ Sistema de preguntas mejorado")
    print("   ✅ Conexión con asesor humano optimizada")
    print("   ✅ Manejo de estados robusto")
    print("   ✅ Navegación por categorías y productos")
    
    # Verificar conexión a BD
    conn = conectar_bd()
    if conn:
        print("✅ Conexión a BD establecida")
        conn.close()
    else:
        print("❌ Error en conexión a BD")
    

    if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.getenv("PORT", 5000)))