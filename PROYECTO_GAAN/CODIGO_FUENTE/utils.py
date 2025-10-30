# utils.py - CIFRADO AES-256 AUTOMÁTICO
from cryptography.fernet import Fernet
import os

# CARPETA DEL PROYECTO
BASE_DIR = os.path.dirname(os.path.abspath(__file__))

# GENERA CLAVE AUTOMÁTICA (solo 1 vez)
clave_path = os.path.join(BASE_DIR, "clave.key")
if not os.path.exists(clave_path):
    clave = Fernet.generate_key()
    with open(clave_path, "wb") as f:
        f.write(clave)
    print("CLAVE AES-256 GENERADA: clave.key")
else:
    with open(clave_path, "rb") as f:
        clave = f.read()

# CIFRADOR
cipher = Fernet(clave)

# CIFRAR AUTOMÁTICO
def cifrar(texto):
    if not texto:
        return None
    return cipher.encrypt(texto.encode()).decode()

# DESCIFRAR AUTOMÁTICO
def descifrar(cifrado):
    if not cifrado:
        return None
    try:
        return cipher.decrypt(cifrado.encode()).decode()
    except:
        return "[ERROR CIFRADO]"