# Barney · Módulo de voz

Presentación animada del módulo de transcripción de voz de **Barney** (Proyecto Intermodular, 2º SMR) y código del módulo.

Web: https://barneymodular-byte.github.io/barney-whisper/

## Controles de la presentación

| Acción | Teclas |
|---|---|
| Avanzar | Clic, Espacio, Enter, → o ↓ |
| Retroceder | ←, ↑, Retroceso o clic derecho |
| Mapa de escenas | M |
| Pantalla completa | F |
| Grabar en la escena «Pruébalo» | R o clic en el micrófono |

## Probar la transcripción en directo

La escena «Pruébalo en directo» graba con el micrófono y envía el audio a `servidor.py`, que se ejecuta en el propio ordenador y transcribe con Groq o con el modelo local. La clave de Groq nunca sale del ordenador.

**Forma rápida (cualquier ordenador con Windows):** abre la carpeta `codigo` y haz doble clic en `iniciar.bat`. La primera vez crea el entorno, instala las librerías y pide la clave de Groq; las siguientes veces arranca el servidor directamente. Deja la ventana abierta mientras se presenta.

**Forma manual:**

```bat
cd codigo
py -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
python servidor.py
```

`servidor.py` debe estar en la misma carpeta que el archivo `.env` con `GROQ_API_KEY=...`.

## Contenido

| Ruta | Qué es |
|---|---|
| `index.html` | Presentación animada |
| `codigo/transcripcion.py` | Transcripción con Groq |
| `codigo/transcripcion_local.py` | Transcripción local adaptada al equipo |
| `codigo/servidor.py` | Servidor que une la web con Groq y el modelo local |
| `codigo/requirements.txt` | Librerías y versiones probadas |
| `codigo/iniciar.bat` | Instala y arranca el servidor con doble clic |

Responsable: Ismael Estévez
