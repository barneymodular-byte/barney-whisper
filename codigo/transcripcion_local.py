# ============================================================
# Barney - Módulo de voz
# Paso 4: transcripción LOCAL con faster-whisper (sin internet)
# El modelo se elige automáticamente según los componentes del equipo.
# ============================================================

# --- Importar librerías ---

import os
# "os" permite saber cuántos núcleos tiene el procesador.

os.environ["HF_HUB_DISABLE_SYMLINKS_WARNING"] = "1"
# Oculta un aviso de Windows al guardar el modelo descargado. Es solo informativo, no es un error.

import time
# "time" sirve para medir cuánto tarda cada parte.

import psutil
# "psutil" permite consultar la memoria RAM del ordenador.

import ctranslate2
# "ctranslate2" es el motor que usa faster-whisper por dentro.
# Lo usamos para saber si hay una tarjeta gráfica NVIDIA compatible (CUDA).

from faster_whisper import WhisperModel
# "WhisperModel" carga un modelo de Whisper y lo ejecuta en nuestro propio ordenador.


# --- 1. Configuración ---

ARCHIVO = "prueba.ogg"
# El mismo audio que usamos con Groq, para que la comparación sea justa.

PISTA = "Órdenes para Barney, asistente de Windows: abre Spotify, Chrome, el bloc de notas, crea una carpeta."
# La misma pista de contexto que en Groq.


# --- 2. Detectar los componentes del equipo ---

def detectar_equipo():
    # Función que revisa el hardware y devuelve sus datos principales.

    hay_gpu = ctranslate2.get_cuda_device_count() > 0
    # True si hay al menos una gráfica NVIDIA que faster-whisper pueda usar.

    ram_gb = psutil.virtual_memory().total / (1024 ** 3)
    # Memoria RAM total, pasada de bytes a gigabytes.

    nucleos = os.cpu_count()
    # Número de núcleos (hilos) del procesador.

    return hay_gpu, ram_gb, nucleos
    # Devuelve los tres datos.


# --- 3. Elegir el modelo según el equipo ---

def elegir_modelo(hay_gpu, ram_gb, nucleos):
    # Decide qué modelo usar. Los límites son una estimación inicial:
    # se ajustarán con los tiempos reales de las pruebas.

    if hay_gpu:
        return "large-v3-turbo", "cuda", "float16", "Calidad similar a Groq (mismo modelo)."
        # Con gráfica NVIDIA: el mismo modelo que usa Groq, ejecutado en la gráfica.

    if ram_gb >= 15 and nucleos >= 8:
        # Ponemos 15 y no 16 porque Windows muestra un poco menos de RAM de la instalada
        # (un equipo de 16 GB aparece como 15,8 GB).
        return "small", "cpu", "int8", "Calidad algo inferior a Groq."
        # Procesador potente sin gráfica: modelo mediano-pequeño.

    if ram_gb >= 7.5:
        # Mismo motivo: un equipo de 8 GB aparece como unos 7,8 GB.
        return "base", "cpu", "int8", "Calidad inferior a Groq; puede fallar en nombres poco comunes."
        # Equipo normal: modelo pequeño para que no tarde demasiado.

    return "tiny", "cpu", "int8", "Calidad baja. Se recomienda usar la transcripción por API (Groq)."
    # Equipo flojo: el modelo más pequeño, y se recomienda la opción en la nube.


hay_gpu, ram_gb, nucleos = detectar_equipo()
# Ejecuta la detección y guarda los resultados.

modelo_elegido, dispositivo, precision, aviso = elegir_modelo(hay_gpu, ram_gb, nucleos)
# Ejecuta la elección y guarda el modelo, el dispositivo (cpu/cuda), la precisión y el aviso.

print(f"Equipo: gráfica NVIDIA={'sí' if hay_gpu else 'no'}, RAM={ram_gb:.1f} GB, núcleos={nucleos}")
# Muestra los componentes detectados.

print(f"Modelo elegido: {modelo_elegido} en {dispositivo}. {aviso}")
# Muestra qué modelo se usará y la comparación de calidad esperada respecto a Groq.


# --- 4. Cargar el modelo ---

inicio_carga = time.perf_counter()
# Momento en que empieza la carga del modelo.

try:
    modelo = WhisperModel(modelo_elegido, device=dispositivo, compute_type=precision)
    # Carga el modelo elegido. La PRIMERA vez lo descarga de Internet.

except Exception as error:
    # Si falla (por ejemplo, hay gráfica pero faltan sus librerías CUDA), no se detiene el programa:

    print(f"No se pudo usar {dispositivo} ({error}). Se usa el procesador con el modelo small.")
    # Avisa del fallo.

    modelo_elegido = "small"
    # Plan B: modelo small...

    modelo = WhisperModel(modelo_elegido, device="cpu", compute_type="int8")
    # ...en el procesador, que funciona en cualquier equipo.

fin_carga = time.perf_counter()
# Momento en que termina la carga. En Barney solo ocurre una vez, al abrir la aplicación.


# --- 5. Transcribir y medir el tiempo ---

inicio = time.perf_counter()
# Momento en que empieza la transcripción.

segmentos, info = modelo.transcribe(
    # Transcribe el audio. Devuelve los trozos de texto ("segmentos") e información del audio ("info").

    ARCHIVO,
    # Archivo de audio a transcribir.

    language="es",
    # Idioma del audio: evita que pierda tiempo detectándolo.

    initial_prompt=PISTA,
    # Pista de contexto (en faster-whisper se llama "initial_prompt").

    beam_size=5,
    # Número de alternativas que compara antes de elegir el texto final. 5 es el valor habitual.
)

texto = " ".join(s.text.strip() for s in segmentos)
# Une todos los segmentos en un solo texto.
# faster-whisper transcribe "bajo demanda", así que el trabajo real ocurre en esta línea.

fin = time.perf_counter()
# Momento en que termina la transcripción.


# --- 6. Mostrar el resultado ---

print("Texto:", texto)
# Muestra el texto transcrito.

print(f"Carga del modelo: {fin_carga - inicio_carga:.2f} segundos")
# Tiempo de carga del modelo (solo al abrir la aplicación).

print(f"Transcripción: {fin - inicio:.2f} segundos")
# Tiempo de la transcripción: es el que se compara con los 0,51 s de Groq.
