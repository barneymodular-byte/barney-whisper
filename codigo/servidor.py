# ============================================================
# Barney - Módulo de voz
# Servidor de transcripción para la web de demostración
#
# La web graba el audio con el micrófono y lo envía a este programa,
# que se ejecuta en el propio ordenador. Aquí se transcribe con
# Groq (nube) o con faster-whisper (local) y se devuelve el texto.
# La clave de Groq nunca sale de este ordenador: se lee del .env.
#
# Uso:  python servidor.py      (deja la ventana abierta)
# ============================================================

# --- Importar librerías ---

import os
# "os" lee variables del sistema (la clave de Groq) y cuenta los núcleos del procesador.

os.environ["HF_HUB_DISABLE_SYMLINKS_WARNING"] = "1"
# Oculta un aviso de Windows al guardar el modelo local. Es solo informativo.

import io
# "io" permite tratar el audio recibido como si fuera un archivo, sin guardarlo en disco.

import json
# "json" sirve para responder a la web con datos ordenados (texto, tiempo, motor...).

import time
# "time" mide cuánto tarda cada transcripción.

import threading
# "threading" carga el modelo local en segundo plano para que el servidor arranque al momento.

from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
# Servidor web que viene incluido en Python: no hace falta instalar nada más.

from urllib.parse import urlparse, parse_qs
# Sirven para leer la dirección de cada petición, por ejemplo: /transcribir?motor=groq

from dotenv import load_dotenv
# Lee el archivo .env con la clave de Groq.

from groq import Groq
# Librería oficial de Groq.

import psutil
# Consulta la memoria RAM del ordenador.

import ctranslate2
# Motor interno de faster-whisper; lo usamos para saber si hay gráfica NVIDIA.

from faster_whisper import WhisperModel
# Transcripción local.


# --- 1. Configuración ---

PUERTO = 8765
# Puerto donde escucha el servidor. La web se conecta a http://localhost:8765

PISTA = "Órdenes para Barney, asistente de Windows: abre Spotify, Chrome, el bloc de notas, crea una carpeta."
# La misma pista de contexto que en los scripts anteriores.

load_dotenv()
# Carga el .env de la carpeta desde la que se ejecuta el servidor.

CLAVE = os.environ.get("GROQ_API_KEY")
# Clave de Groq. Si no existe, el modo Groq avisará con un error claro en lugar de cerrarse.

cliente_groq = Groq(api_key=CLAVE) if CLAVE else None
# Cliente de Groq, solo si hay clave.


# --- 2. Elegir el modelo local según el equipo (igual que transcripcion_local.py) ---

def detectar_equipo():
    hay_gpu = ctranslate2.get_cuda_device_count() > 0
    # True si hay una gráfica NVIDIA que faster-whisper pueda usar.
    ram_gb = psutil.virtual_memory().total / (1024 ** 3)
    # RAM total en gigabytes.
    nucleos = os.cpu_count()
    # Núcleos del procesador.
    return hay_gpu, ram_gb, nucleos


def elegir_modelo(hay_gpu, ram_gb, nucleos):
    if hay_gpu:
        return "large-v3-turbo", "cuda", "float16"
        # Con gráfica NVIDIA: el mismo modelo que usa Groq.
    if ram_gb >= 15 and nucleos >= 8:
        return "small", "cpu", "int8"
        # Procesador potente sin gráfica.
    if ram_gb >= 7.5:
        return "base", "cpu", "int8"
        # Equipo normal.
    return "tiny", "cpu", "int8"
    # Equipo flojo.


hay_gpu, ram_gb, nucleos = detectar_equipo()
# Revisa el equipo una sola vez, al arrancar.

modelo_nombre, dispositivo, precision = elegir_modelo(hay_gpu, ram_gb, nucleos)
# Modelo elegido para este ordenador.

modelo_local = None
# Aquí se guardará el modelo cuando termine de cargarse.

estado_local = "cargando"
# Estado del modelo local: "cargando", "listo" o "error".


def cargar_modelo_local():
    # Carga el modelo en segundo plano. La primera vez lo descarga de Internet.
    global modelo_local, estado_local, modelo_nombre
    try:
        modelo_local = WhisperModel(modelo_nombre, device=dispositivo, compute_type=precision)
    except Exception as error:
        if dispositivo != "cuda":
            # Sin gráfica no hay plan B: normalmente es un fallo de descarga (sin internet).
            print("No se pudo cargar el modelo local:", error)
            estado_local = "error"
            return
        # Si la gráfica no se puede usar, plan B: modelo small en el procesador.
        print(f"No se pudo usar la gráfica ({error}). Se usa small en el procesador.")
        try:
            modelo_nombre = "small"
            modelo_local = WhisperModel("small", device="cpu", compute_type="int8")
        except Exception as error2:
            print("No se pudo cargar el modelo local:", error2)
            estado_local = "error"
            return
    estado_local = "listo"
    print(f"Modelo local listo: {modelo_nombre}")


threading.Thread(target=cargar_modelo_local, daemon=True).start()
# Empieza a cargar el modelo sin bloquear el servidor.


# --- 3. Las dos formas de transcribir ---

def transcribir_groq(audio, nombre):
    # Envía el audio a Groq y devuelve el texto.
    if not cliente_groq:
        raise RuntimeError("No hay clave de Groq en el archivo .env")
    resultado = cliente_groq.audio.transcriptions.create(
        file=(nombre, audio),              # El audio, con un nombre que indica su formato.
        model="whisper-large-v3-turbo",    # Modelo de Groq.
        language="es",                     # Español.
        prompt=PISTA,                      # Pista de contexto.
        temperature=0,                     # Resultado estable.
    )
    return resultado.text.strip()


def transcribir_local(audio):
    # Transcribe en este ordenador con el modelo cargado.
    if estado_local != "listo":
        raise RuntimeError("El modelo local todavía se está cargando" if estado_local == "cargando" else "El modelo local no se pudo cargar")
    segmentos, info = modelo_local.transcribe(io.BytesIO(audio), language="es", initial_prompt=PISTA, beam_size=5, vad_filter=True,
                                                  condition_on_previous_text=False, max_new_tokens=96)
    # io.BytesIO convierte los bytes del audio en un "archivo" en memoria.
    # vad_filter=True ignora los trozos sin voz, para que el modelo no "se invente" frases con el ruido.
    # condition_on_previous_text=False y max_new_tokens=96 evitan que se quede repitiendo frases sin fin.
    return " ".join(s.text.strip() for s in segmentos)


# --- 4. El servidor web ---

class Manejador(BaseHTTPRequestHandler):
    # Atiende cada petición que llega desde la web.

    def cabeceras(self, codigo=200, tipo="application/json"):
        # Respuestas comunes. Permiten que la web (en GitHub Pages) hable con este ordenador.
        self.send_response(codigo)
        self.send_header("Content-Type", tipo)
        self.send_header("Access-Control-Allow-Origin", "*")
        # Permite peticiones desde cualquier página (la web de Barney).
        self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")
        self.send_header("Access-Control-Allow-Private-Network", "true")
        # Chrome exige esta cabecera para que una web de Internet acceda a "localhost".
        self.end_headers()

    def responder(self, datos, codigo=200):
        # Envía una respuesta en formato JSON.
        self.cabeceras(codigo)
        self.wfile.write(json.dumps(datos, ensure_ascii=False).encode("utf-8"))

    def do_OPTIONS(self):
        # El navegador pregunta antes de enviar el audio si tiene permiso. Le decimos que sí.
        self.cabeceras(204)

    def do_GET(self):
        # /estado: la web comprueba que el servidor está encendido y qué modelo local usa.
        if urlparse(self.path).path == "/estado":
            self.responder({
                "ok": True,
                "groq": bool(cliente_groq),
                "local": estado_local,
                "modelo": modelo_nombre,
                "equipo": {"gpu": hay_gpu, "ram_gb": round(ram_gb, 1), "nucleos": nucleos},
            })
        else:
            self.responder({"ok": False, "error": "Ruta no encontrada"}, 404)

    def do_POST(self):
        # /transcribir?motor=groq|local : recibe el audio y devuelve el texto.
        url = urlparse(self.path)
        if url.path != "/transcribir":
            return self.responder({"ok": False, "error": "Ruta no encontrada"}, 404)

        motor = parse_qs(url.query).get("motor", ["groq"])[0]
        # Motor elegido en la web.

        largo = int(self.headers.get("Content-Length", 0))
        audio = self.rfile.read(largo)
        # Lee los bytes del audio enviados por la web.

        tipo = self.headers.get("Content-Type", "audio/webm")
        nombre = "audio.ogg" if "ogg" in tipo else "audio.mp4" if "mp4" in tipo else "audio.webm"
        # Nombre de archivo según el formato que grabó el navegador.

        if not audio:
            return self.responder({"ok": False, "error": "No ha llegado audio"}, 400)

        try:
            inicio = time.perf_counter()
            texto = transcribir_groq(audio, nombre) if motor == "groq" else transcribir_local(audio)
            segundos = time.perf_counter() - inicio
            # Tiempo solo de la transcripción.
        except Exception as error:
            print("Error:", error)
            return self.responder({"ok": False, "error": str(error)}, 500)

        etiqueta = "Groq · whisper-large-v3-turbo" if motor == "groq" else f"Local · {modelo_nombre}"
        print(f"[{etiqueta}] {segundos:.2f} s → {texto}")
        # Muestra cada transcripción en la ventana del servidor.

        self.responder({"ok": True, "motor": etiqueta, "texto": texto, "segundos": round(segundos, 3)})

    def log_message(self, *args):
        pass
        # Oculta los mensajes automáticos del servidor para que la ventana quede limpia.


# --- 5. Arrancar ---

if __name__ == "__main__":
    print("=" * 52)
    print(" Barney · servidor de transcripción")
    print(f" Equipo: gráfica NVIDIA={'sí' if hay_gpu else 'no'}, RAM={ram_gb:.1f} GB, núcleos={nucleos}")
    print(f" Groq: {'listo' if cliente_groq else 'SIN CLAVE (.env)'} · Local: cargando {modelo_nombre}…")
    print(f" Escuchando en http://localhost:{PUERTO}  (Ctrl + C para parar)")
    print("=" * 52)
    ThreadingHTTPServer(("127.0.0.1", PUERTO), Manejador).serve_forever()
    # Solo acepta conexiones desde este mismo ordenador (127.0.0.1), no desde la red.
