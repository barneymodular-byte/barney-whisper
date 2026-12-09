# Barney · Módulo de voz

Módulo de transcripción de voz de **Barney**, el asistente de voz del Proyecto Intermodular de 2º SMR.

La web con la explicación paso a paso está en `index.html` y se publica con GitHub Pages.

## Contenido

| Ruta | Qué es |
|---|---|
| `index.html` | Web con la decisión de diseño, la construcción paso a paso, resultados y problemas resueltos |
| `img/` | Capturas del proceso |
| `codigo/transcripcion.py` | Transcripción con Groq (whisper-large-v3-turbo) |
| `codigo/transcripcion_local.py` | Transcripción local con faster-whisper, adaptada al equipo |
| `codigo/requirements.txt` | Librerías y versiones probadas |

## Instalación en Windows

```bat
py -m venv .venv
.venv\Scripts\activate
pip install -r codigo\requirements.txt
```

Crea un archivo `.env` en la carpeta donde ejecutes los scripts con tu clave de Groq:

```
GROQ_API_KEY=tu_clave
```

El archivo `.env` está en `.gitignore` y **nunca** debe subirse al repositorio.

Responsable: Ismael Estévez
