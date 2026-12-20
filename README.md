# Panel de Estudio Medicina Humana UNAP 2026 · Tutor IA + PDFs

Aplicación local de estudio nocturno para Medicina Humana (UNAP 2026) con tus PDFs reales indexados, banco ampliado a **47 preguntas verificadas** (25 UNAP + 22 textuales de `BIOQUIMICA ORGANICA (2).pdf`, pp. 83–104), **36 flashcards verificadas**, 6 láminas interactivas con pines, subida de nuevos PDFs con clasificación automática en los 20 temas UNAP y **Tutor UNAP** conectado a la Gemini API.

## Arranque rápido en Windows 11 (5 pasos)

1. **Abre la carpeta del proyecto** (`panel_estudio_unap`) en el Explorador de Windows o como workspace en Antigravity.
2. **Consigue tu clave de Vertex AI Express Mode** (empieza con `AQ.`, no requiere Project ID ni credenciales de service account).
3. **Configura `.env`**: abre el archivo `.env` (o copia `.env.example` a `.env`) con el Bloc de notas y pega tu clave en la línea:
   ```env
   GEMINI_API_KEY=AQ.tu_clave_aqui
   ```
   *(El servidor usa el SDK oficial `google-genai` con `vertexai=True`. Nunca compartas tu `.env`; la clave nunca se expone al navegador).*
4. **Inicia el servidor**: haz doble clic en **`iniciar_panel.bat`** (o ejecuta en PowerShell: `.venv\Scripts\python.exe server.py`).
5. **Estudia en tu navegador**: se abrirá automáticamente **http://127.0.0.1:8000** con todas tus vistas, el botón **Tutor UNAP** en la barra superior y el cargador de nuevos PDFs en la pestaña **Mis 7 PDFs**.

## Endpoints locales incluidos
- `GET /` — Sirve `panel_estudio_unap_1mes.html`.
- `GET /api/health` — Verifica estado del servidor, clave Gemini y total de PDFs indexados.
- `GET /api/pdfs` — Lista los PDFs en `pdfs/` con páginas y temas UNAP 2026 detectados.
- `POST /api/pdfs/upload` — Guarda un nuevo PDF en `pdfs/`, extrae su texto y lo clasifica en los 20 temas UNAP.
- `POST /api/tutor` — Conecta el panel **Tutor UNAP** (Nivel Profesor, Modo Feynman y Dudas con PDFs + búsqueda web) a Gemini API usando extractos reales citados por archivo y página.

## Despliegue en la nube gratis 24/7 (Render, sin tener la PC encendida)
1. Crea un repositorio **Privado** en [GitHub](https://github.com/new) llamado `panel-estudio-unap`.
2. Sube los archivos del proyecto (`server.py`, `panel_estudio_unap_1mes.html`, `requirements.txt`, `render.yaml`, `Procfile`, `.gitignore`, `.env.example`, `README.md` y la carpeta `pdfs/`). **Nunca subas `.env` ni `.venv`**.
3. Entra a [Render](https://dashboard.render.com) con tu cuenta de GitHub → **New + → Blueprint** (o **Web Service**) y selecciona tu repositorio `panel-estudio-unap`.
4. Render detectará `render.yaml` automáticamente; solo pega tu clave `AQ....` en la variable de entorno `GEMINI_API_KEY`.
5. Haz clic en **Deploy** y en ~2 minutos tendrás tu enlace HTTPS permanente (`https://panel-estudio-unap-2026.onrender.com`) para entrar desde tu celular con 4G/5G o cualquier dispositivo.
