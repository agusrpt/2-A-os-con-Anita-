# WhatsApp Chat Stats

App de escritorio/terminal que analiza **cualquier export de chat de WhatsApp** (`.txt` o `.zip`, en español o inglés, Android o iPhone) y genera un informe visual completo: mensajes por persona, palabras, emojis, stickers más usados, frases, horarios, rachas, sesiones, tiempos de respuesta, mensajes récord, datos curiosos y 10 preguntas para jugar.

Funciona 100 % en local, sin cuentas ni internet. Solo necesita **Python 3** (sin librerías externas). Opcionalmente usa `ffmpeg` o ImageMagick para convertir los stickers top a PNG.

---

## Cómo usarla

### 1. Desde el escritorio (lo más fácil)

Hacé doble clic en el acceso directo **WhatsApp Chat Stats** del escritorio o en el menú de aplicaciones:

1. Se abre un selector de archivos.
2. Elegí el `.txt` o `.zip` exportado de WhatsApp.
3. Al terminar, te avisa y te ofrece abrir el informe HTML en el navegador.

También podés ejecutar el lanzador desde una terminal:

```bash
cd "/home/agus/Descargas/WhatsApp Chat Stats"
./abrir-whatsapp-stats.sh                 # abre el selector
./abrir-whatsapp-stats.sh "chat.txt"      # analiza un archivo puntual
```

### 2. Desde la terminal con Python

```bash
# Chat .txt (con o sin carpeta de multimedia al lado)
python3 whatsapp_stats.py "/ruta/al/Chat de WhatsApp con alguien.txt"

# Export completo en .zip (extrae chat + multimedia temporalmente)
python3 whatsapp_stats.py "/ruta/al/WhatsApp Chat.zip"

# Elegir carpeta de salida
python3 whatsapp_stats.py "chat.txt" -o "/ruta/de/salida"

# Sin selector: analizar y elegir opciones
python3 whatsapp_stats.py "chat.txt" --session-gap 90 --max-stickers-png 10
```

Si ejecutás `python3 whatsapp_stats.py` sin argumentos y hay entorno gráfico, abre el selector con `zenity`. Sin entorno gráfico muestra un menú con los chats encontrados en `Descargas` y el directorio actual.

---

## Qué genera

Por defecto crea la carpeta `Analisis - <nombre del chat>` junto al archivo de entrada (si ya existe, agrega ` (2)`, ` (3)`, etc.):

| Archivo | Contenido |
|---|---|
| **`informe.html`** | Informe visual autocontenido (se abre en cualquier navegador). Incluye tarjetas, gráficos de barras por hora, galería de stickers top, curiosidades y preguntas con respuesta desplegable. |
| `informe.md` | El mismo informe en Markdown (ideal para leer o compartir en texto). |
| `reporte.md` | Tablas extendidas: año, mes, hora, día de semana, top días/horas por persona, bigramas, palabras, etc. |
| `stats.json` | Todos los datos numéricos en JSON, listo para reutilizar. |
| `stickers_top/` | Los stickers más usados convertidos a PNG (si están los archivos multimedia y hay `ffmpeg`/ImageMagick). |

### Estadísticas incluidas

- **Por persona:** mensajes y % del total, palabras, caracteres, promedios, preguntas, exclamaciones, mayúsculas, mensajes solo de emojis, stickers, fotos, videos, audios, documentos, emojis, risas, editados, eliminados y multimedia omitida.
- **Tiempo:** mensajes por año, mes, día, hora y día de la semana; top días y horas por persona; rachas; sesiones (corte configurable); silencios más largos; tiempo de respuesta (mediana, promedio, % en menos de 30 s / 1 min / 5 min); quién abre y cierra el día; monólogos.
- **Palabras:** top palabras con y sin muletillas por persona y global, bigramas, palabras sueltas y mensajes exactos repetidos.
- **Emojis:** ranking global y por persona.
- **Frases:** "te amo" y variantes (`te amooo`, `t amo`, `teamo`), "te quiero", "amor", "perdón", "muak", "dale", risas, "hola", "buenas noches", etc., con desglose por persona y primer "te amo".
- **Stickers:** cantidad enviada, distintos (agrupados por contenido mediante hash MD5 si están los archivos), top general y top por persona. WhatsApp reutiliza el nombre de archivo de cada sticker, por eso contar repeticiones del nombre en el `.txt` ya es una medida fiable; el hash confirma que no haya archivos distintos con el mismo nombre.
- **Mensajes notables:** más largos, repetidos, primer y último mensaje, mensajes de sistema detectados.
- **Extras:** datos curiosos generados dinámicamente y 10 preguntas para jugar (con respuestas ocultas en el HTML).

---

## Opciones de línea de comandos

| Opción | Descripción |
|---|---|
| `chat` | Ruta al `.txt` o `.zip`. Si se omite, abre el selector. |
| `-o`, `--out CARPETA` | Carpeta de salida. |
| `--date-order {auto,dmy,mdy}` | Orden de fecha. Por defecto `auto` detecta automáticamente `DD/MM` o `MM/DD`. |
| `--session-gap MINUTOS` | Minutos de silencio que cortan una sesión (por defecto `60`). |
| `--max-stickers-png N` | Cuántos stickers top exportar como PNG (por defecto `6`). |
| `--no-stickers-png` | No convertir stickers a PNG. |
| `--version` | Muestra la versión. |

---

## Tipos de export soportados

- **Android en español:** `21/10/2024, 10:46 p. m. - Autor: texto`, incluidos los marcadores `‎` (LRM), `‎STK-...webp (archivo adjunto)`, `<Multimedia omitido>`, `<Se editó este mensaje.>`, `Se eliminó este mensaje.` y `Eliminaste este mensaje.`.
- **Android en inglés / 24 h:** `21/10/2024, 22:46 - Author: text`, `<Media omitted>`, `This message was deleted`, `You deleted this message`, etc.
- **iPhone (iOS):** `[21/10/2024, 10:46:12 p. m.] Autor: texto` y `<attached: archivo.ext>`.
- **Fechas `MM/DD/YYYY`:** se detectan solas cuando aparece algún día mayor a 12 en el primer campo; si tu chat es completamente ambiguo (todos los días ≤ 12), podés forzar `--date-order mdy`.
- **Mensajes multilínea:** se unen a la línea anterior.
- **Mensajes de sistema:** se excluyen de los mensajes de usuario y se listan aparte.
- **ZIP:** se extraen chat y multimedia a una carpeta temporal (con protección contra rutas maliciosas), se indexan también archivos en subcarpetas y se borra todo al terminar.

## Requisitos y notas

- **Python 3.8 o superior** (probado con Python 3.14). Solo biblioteca estándar.
- Opcional: `ffmpeg`, `magick`/`convert` (ImageMagick) para stickers PNG; `zenity` y `xdg-open` para la interfaz gráfica y notificaciones en Linux.
- **Privacidad:** todo el procesamiento es local; el informe HTML incrusta las imágenes de stickers top en base64, así que es un archivo autocontenido (abrilo con cuidado si lo compartís).
- Si exportás el chat **sin multimedia**, las estadísticas de texto, emojis, palabras y stickers por nombre funcionan igual; solo no vas a ver las imágenes de los stickers ni la agrupación por hash (se agrupa por nombre de archivo).
- El export de WhatsApp **no incluye registro de llamadas**; la app solo cuenta menciones de la palabra "llamada" en el texto.
- La multimedia omitida (`<Multimedia omitido>`) no se puede clasificar por tipo; se cuenta aparte.
- Las palabras se normalizan a minúsculas y sin tildes, conservando la `ñ` (así "mañana" no se confunde con "manana").
- Los mensajes eliminados (`Se eliminó este mensaje.` / `Eliminaste este mensaje.`) se cuentan como eliminados y no suman palabras.
- En chats grupales, cada participante se detecta automáticamente como autor.

## Estructura del proyecto

```
WhatsApp Chat Stats/
├── whatsapp_stats.py            # app completa (un solo archivo, sin dependencias)
├── abrir-whatsapp-stats.sh      # lanzador para terminal
├── icono.svg                    # icono del acceso directo
└── README.md
```

El acceso directo instalado está en `~/.local/share/applications/whatsapp-chat-stats.desktop` y en `~/Escritorio/whatsapp-chat-stats.desktop`.

## Probar rápido

```bash
cd "/home/agus/Descargas/WhatsApp Chat Stats"
python3 -m py_compile whatsapp_stats.py
./abrir-whatsapp-stats.sh "/home/agus/Descargas/chat con ani y scripts/Chat de WhatsApp con anii 💞.txt" -o /tmp/prueba_whatsapp
```
