-- Crear base de datos
CREATE DATABASE IF NOT EXISTS proyecto_gaan CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
USE proyecto_gaan;

-- Tabla de usuarios del sistema
CREATE TABLE usuarios (
  id INT AUTO_INCREMENT PRIMARY KEY,
  nombre_usuario VARCHAR(100) NOT NULL UNIQUE,
  contrasena_hash VARCHAR(255) NOT NULL,
  rol ENUM('admin','soporte') DEFAULT 'soporte',
  creado_en TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Tabla de clientes
CREATE TABLE clientes (
  id INT AUTO_INCREMENT PRIMARY KEY,
  nombre VARCHAR(150),
  telefono VARCHAR(32) UNIQUE,
  correo VARCHAR(150),
  creado_en TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Tabla de pedidos
CREATE TABLE pedidos (
  id INT AUTO_INCREMENT PRIMARY KEY,
  id_cliente INT,
  estado ENUM('pendiente','confirmado','enviado','cancelado') DEFAULT 'pendiente',
  total DECIMAL(10,2) DEFAULT 0,
  referencia_externa VARCHAR(100),
  creado_en TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
  FOREIGN KEY (id_cliente) REFERENCES clientes(id) ON DELETE SET NULL
);

-- Tabla de mensajes (usada por Flask y Dialogflow)
CREATE TABLE mensajes (
  id INT AUTO_INCREMENT PRIMARY KEY,
  id_cliente INT,
  direccion ENUM('entrada','salida'),
  contenido TEXT,
  metadatos JSON,
  creado_en TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
  FOREIGN KEY (id_cliente) REFERENCES clientes(id) ON DELETE SET NULL
);

-- Tabla de registros (para logs o eventos)
CREATE TABLE registros (
  id INT AUTO_INCREMENT PRIMARY KEY,
  nivel VARCHAR(20),
  mensaje TEXT,
  creado_en TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
