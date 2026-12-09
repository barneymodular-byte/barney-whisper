# ============================================================
# Barney - Módulo de voz
# Paso 3: primera transcripción de un archivo de audio con Groq
# ============================================================

# --- Importar librerías ---

import os
# "os" permite leer variables del sistema; la usamos para obtener la clave de Groq.

import time
# "time" sirve para medir cuánto tarda la transcripción.

from dotenv import load_dotenv
# "load_dotenv" lee el archivo .env y carga su contenido como variables del sistema.

from groq import Groq
# "Groq" es la librería oficial para conectarse a la API de Groq desde Python.


# --- 1. Conectar con Groq ---

load_dotenv()
# Lee el archivo .env de la carpeta del proyecto (donde está GROQ_API_KEY).
# Así la clave nunca aparece escrita dentro del código.

cliente = Groq(api_key=os.environ["GROQ_API_KEY"])
# Crea el "cliente": el objeto que se comunica con Groq usando nuestra clave.
# Si la clave no existe en el .env, el programa se detiene con un error (KeyError).


# --- 2. Preparar la pista (prompt) ---

PISTA = "Órdenes para Barney, asistente de Windows: abre Spotify, Chrome, el bloc de notas, crea una carpeta."
# Texto de contexto que se envía junto al audio.
# Ayuda a Whisper a escribir bien los nombres de programas y el estilo de las órdenes.
# No es una orden para el modelo: solo le da contexto.


# --- 3. Enviar el audio y medir el tiempo ---

ARCHIVO = "prueba.ogg"
# Nombre del archivo de audio que vamos a transcribir (grabado con el móvil).

inicio = time.perf_counter()
# Guarda el momento exacto en que empieza la transcripción.

with open(ARCHIVO, "rb") as audio:
    # Abre el archivo de audio en modo "rb" (lectura binaria), porque el audio no es texto.
    # "with" hace que el archivo se cierre solo al terminar.

    resultado = cliente.audio.transcriptions.create(
        # Pide a Groq que transcriba el audio. Devuelve el resultado en la variable "resultado".

        file=audio,
        # El archivo de audio que se envía.

        model="whisper-large-v3-turbo",
        # Modelo de transcripción: Whisper (creado por OpenAI) ejecutado en los servidores de Groq.

        language="es",
        # Idioma del audio. Indicarlo mejora la precisión y evita que pierda tiempo detectándolo.

        prompt=PISTA,
        # La pista de contexto definida arriba.

        temperature=0,
        # 0 = resultado lo más estable y literal posible, sin "creatividad" del modelo.
    )

fin = time.perf_counter()
# Guarda el momento en que llega la respuesta de Groq.
# El tiempo medido incluye el envío por internet: es el retraso real que notará el usuario.


# --- 4. Mostrar el resultado ---

print("Texto:", resultado.text)
# Muestra el texto transcrito.

print(f"Ha tardado {fin - inicio:.2f} segundos")
# Muestra el tiempo de la transcripción con 2 decimales (fin - inicio).
