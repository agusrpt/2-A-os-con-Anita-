#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
WhatsApp Chat Stats — versión web local
=======================================
Levanta un servidor local (solo 127.0.0.1) y abre una página en el navegador
para subir un chat exportado (.txt o .zip), analizarlo y ver el informe HTML.

Uso:
    python3 servidor_web.py                 # abre el navegador en http://127.0.0.1:8765
    python3 servidor_web.py --puerto 9000
    python3 servidor_web.py --no-abrir      # no abre el navegador automáticamente

No requiere dependencias externas (solo la biblioteca estándar de Python 3).
"""

from __future__ import annotations

import argparse
import io
import json
import mimetypes
import os
import re
import shutil
import sys
import tempfile
import threading
import time
import traceback
import types
import urllib.parse
import urllib.request
import uuid
import webbrowser
import zipfile
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
if str(BASE_DIR) not in sys.path:
    sys.path.insert(0, str(BASE_DIR))

import whatsapp_stats as core  # noqa: E402

APP_NAME = core.APP_NAME
VERSION = core.VERSION
WEB_DIR = BASE_DIR / "web"
INDEX_HTML = WEB_DIR / "index.html"
ICON_SVG = BASE_DIR / "icono.svg"

MAX_CHAT_BYTES = 4 * 1024 * 1024 * 1024       # 4 GB para el .txt/.zip
MAX_MEDIA_BATCH = 512 * 1024 * 1024             # 512 MB por lote de stickers
SESSION_TTL = 6 * 3600                          # 6 horas

ROOT_TMP = Path(tempfile.mkdtemp(prefix="wa_chat_web_"))
_SESSIONS: dict[str, dict] = {}
_SESSIONS_LOCK = threading.RLock()


# --------------------------------------------------------------------------- #
#  Sesiones y utilidades
# --------------------------------------------------------------------------- #

def _new_session() -> str:
    sid = uuid.uuid4().hex
    d = ROOT_TMP / sid
    (d / "media").mkdir(parents=True, exist_ok=True)
    with _SESSIONS_LOCK:
        _SESSIONS[sid] = {
            "dir": d,
            "chat": None,
            "chat_name": None,
            "media_count": 0,
            "result": None,
            "created": time.time(),
            "analyzing": False,
        }
    return sid


def _get_session(sid: str) -> dict | None:
    if not sid or not re.fullmatch(r"[0-9a-f]{32}", sid):
        return None
    with _SESSIONS_LOCK:
        return _SESSIONS.get(sid)


def _cleanup_old_sessions() -> None:
    now = time.time()
    with _SESSIONS_LOCK:
        old = [sid for sid, s in _SESSIONS.items()
               if now - s.get("created", now) > SESSION_TTL and not s.get("analyzing")]
        for sid in old:
            s = _SESSIONS.pop(sid, None)
            if s:
                shutil.rmtree(s["dir"], ignore_errors=True)


def _safe_name(name: str, maxlen: int = 180) -> str:
    name = str(name or "").replace("\\", "/").split("/")[-1]
    name = name.replace("\x00", "").strip()
    name = re.sub(r"[\x00-\x1f\x7f]", "", name)
    name = name.strip(" .")
    if not name or name in (".", ".."):
        name = "archivo"
    return name[:maxlen]


def _json_bytes(obj) -> bytes:
    return json.dumps(obj, ensure_ascii=False).encode("utf-8")


def _extract_files_from_zip(zip_path: Path, dest: Path, max_files: int = 8000) -> int:
    """Extrae solo archivos de imagen/audio/video (no el .txt) de un ZIP."""
    written = 0
    try:
        with zipfile.ZipFile(zip_path) as zf:
            for info in zf.infolist():
                if info.is_dir():
                    continue
                low = info.filename.lower()
                if not low.endswith((".webp", ".jpg", ".jpeg", ".png", ".gif",
                                     ".opus", ".mp3", ".m4a", ".ogg", ".wav",
                                     ".mp4", ".3gp", ".mov")):
                    continue
                if written >= max_files:
                    break
                name = _safe_name(info.filename)
                if not name:
                    continue
                target = dest / name
                target.parent.mkdir(parents=True, exist_ok=True)
                with zf.open(info) as src, open(target, "wb") as dst:
                    shutil.copyfileobj(src, dst)
                written += 1
    except Exception:
        pass
    return written


def _summary_for_web(stats: dict, sid: str) -> dict:
    authors = stats["orden_autores"]
    aut = stats["autores"]
    st = stats["stickers"]
    top_sticker = None
    if st.get("top"):
        t0 = st["top"][0]
        top_sticker = {
            "archivo": t0["archivo"],
            "veces": t0["veces"],
            "por_autor": t0.get("por_autor", {}),
        }
    return {
        "archivo": stats["meta"]["archivo"],
        "titulo": stats["meta"]["titulo"],
        "mensajes": stats["mensajes_totales"],
        "dias_calendario": stats["dias_calendario"],
        "dias_activos": stats["dias_activos"],
        "racha_max_dias": stats["racha_max_dias"],
        "prom_dia": stats["prom_mensajes_por_dia_activo"],
        "primer_mensaje": stats["primer_mensaje"],
        "ultimo_mensaje": stats["ultimo_mensaje"],
        "autores": [
            {
                "nombre": a,
                "mensajes": aut[a]["mensajes"],
                "porcentaje": aut[a]["porcentaje"],
                "stickers": aut[a]["stickers"],
            }
            for a in authors
        ],
        "top_sticker": top_sticker,
        "te_amo": stats["te_amo_variantes"],
        "palabra_top": stats["top_palabras_global"][0] if stats["top_palabras_global"] else None,
        "exportados_png": len(st.get("exportados_png") or []),
        "urls": {
            "html": f"/resultado/{sid}/informe.html",
            "md": f"/resultado/{sid}/informe.md",
            "reporte": f"/resultado/{sid}/reporte.md",
            "json": f"/resultado/{sid}/stats.json",
            "zip": f"/descargar/{sid}",
        },
    }


def _build_result_zip(result_dir: Path) -> bytes:
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as zf:
        for p in sorted(result_dir.rglob("*")):
            if p.is_file():
                zf.write(p, p.relative_to(result_dir).as_posix())
    return buf.getvalue()


# --------------------------------------------------------------------------- #
#  Handler HTTP
# --------------------------------------------------------------------------- #

class Handler(BaseHTTPRequestHandler):
    server_version = f"WhatsAppChatStatsWeb/{VERSION}"

    # ---------- helpers ----------
    def log_message(self, fmt, *args):  # silencioso salvo WA_WEB_VERBOSE=1
        if os.environ.get("WA_WEB_VERBOSE"):
            super().log_message(fmt, *args)

    def _send(self, code: int, body: bytes | str = b"", ctype: str = "text/plain; charset=utf-8",
              extra_headers: dict | None = None, cors: bool = False) -> None:
        if isinstance(body, str):
            body = body.encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        if extra_headers:
            for k, v in extra_headers.items():
                self.send_header(k, v)
        self.end_headers()
        try:
            self.wfile.write(body)
        except (BrokenPipeError, ConnectionResetError):
            pass

    def _json(self, code: int, obj) -> None:
        self._send(code, _json_bytes(obj), "application/json; charset=utf-8")

    def _error(self, code: int, msg: str) -> None:
        self._json(code, {"ok": False, "error": msg})

    def _parse_url(self):
        parsed = urllib.parse.urlsplit(self.path)
        qs = urllib.parse.parse_qs(parsed.query)
        return parsed.path, {k: v[0] for k, v in qs.items() if v}, parsed

    def _read_json_body(self, limit: int = 1_000_000) -> dict:
        try:
            n = int(self.headers.get("Content-Length") or 0)
        except ValueError:
            n = 0
        if n <= 0:
            return {}
        if n > limit:
            raise ValueError("Cuerpo demasiado grande.")
        raw = self.rfile.read(n)
        return json.loads(raw.decode("utf-8")) if raw else {}

    # ---------- GET ----------
    def do_GET(self):
        try:
            _cleanup_old_sessions()
            path, q, parsed = self._parse_url()

            if path in ("/", "/index.html"):
                return self._serve_file(INDEX_HTML, "text/html; charset=utf-8")
            if path in ("/icono.svg", "/favicon.ico", "/favicon.svg"):
                return self._serve_file(ICON_SVG, "image/svg+xml")
            if path == "/api/salud":
                return self._json(200, {"ok": True, "app": APP_NAME, "version": VERSION})

            if path.startswith("/resultado/"):
                rest = path[len("/resultado/"):]
                if "/" not in rest:
                    return self._error(404, "Archivo no encontrado.")
                sid, rel = rest.split("/", 1)
                ses = _get_session(sid)
                if not ses or not ses.get("result"):
                    return self._error(404, "Todavía no hay resultados para esta sesión.")
                rel = urllib.parse.unquote(rel)
                base = Path(ses["result"]).resolve()
                target = (base / rel).resolve()
                try:
                    target.relative_to(base)
                except ValueError:
                    return self._error(403, "Ruta no permitida.")
                if not target.is_file():
                    return self._error(404, "Archivo no encontrado.")
                ctype = mimetypes.guess_type(str(target))[0] or "application/octet-stream"
                if ctype in ("text/html", "text/markdown", "application/json"):
                    ctype += "; charset=utf-8"
                data = target.read_bytes()
                extra = {}
                if q.get("descargar") == "1":
                    extra["Content-Disposition"] = f'attachment; filename="{target.name}"'
                return self._send(200, data, ctype, extra_headers=extra)

            if path.startswith("/descargar/"):
                sid = path[len("/descargar/"):].strip("/")
                ses = _get_session(sid)
                if not ses or not ses.get("result"):
                    return self._error(404, "No hay resultados para descargar.")
                data = _build_result_zip(Path(ses["result"]))
                return self._send(
                    200, data, "application/zip",
                    extra_headers={"Content-Disposition": 'attachment; filename="whatsapp-chat-stats.zip"'},
                )

            return self._error(404, "No encontrado.")
        except (BrokenPipeError, ConnectionResetError):
            pass
        except Exception as e:
            traceback.print_exc()
            try:
                self._error(500, f"Error interno: {e}")
            except Exception:
                pass

    def _serve_file(self, p: Path, ctype: str) -> None:
        if not p.is_file():
            return self._error(404, "Archivo no encontrado.")
        self._send(200, p.read_bytes(), ctype)

    # ---------- POST ----------
    def do_POST(self):
        try:
            _cleanup_old_sessions()
            path, q, _parsed = self._parse_url()

            if path == "/api/sesion":
                sid = _new_session()
                return self._json(200, {"ok": True, "sid": sid})

            if path == "/api/chat":
                return self._api_chat(q)

            if path == "/api/media":
                return self._api_media(q)

            if path == "/api/analizar":
                return self._api_analizar(q)

            if path == "/api/apagar":
                self._json(200, {"ok": True, "mensaje": "Servidor apagándose."})
                threading.Thread(target=self.server.shutdown, daemon=True).start()
                return

            return self._error(404, "Endpoint no encontrado.")
        except (BrokenPipeError, ConnectionResetError):
            pass
        except Exception as e:
            traceback.print_exc()
            try:
                self._error(500, f"Error interno: {e}")
            except Exception:
                pass

    def _discard_body(self, remaining: int) -> None:
        while remaining > 0:
            chunk = self.rfile.read(min(1 << 20, remaining))
            if not chunk:
                break
            remaining -= len(chunk)

    def _api_chat(self, q: dict) -> None:
        sid = q.get("sid", "")
        ses = _get_session(sid)
        if not ses:
            self._discard_body(self._content_length())
            return self._error(400, "Sesión inválida o expirada.")
        name = _safe_name(q.get("nombre", "chat.txt"))
        if not name.lower().endswith((".txt", ".zip")):
            self._discard_body(self._content_length())
            return self._error(400, "El archivo debe ser un .txt o .zip exportado de WhatsApp.")
        length = self._content_length()
        if length <= 0:
            return self._error(400, "Archivo vacío.")
        if length > MAX_CHAT_BYTES:
            self._discard_body(length)
            return self._error(413, "El archivo es demasiado grande.")
        uploads = ses["dir"]
        uploads.mkdir(parents=True, exist_ok=True)
        dest = uploads / name
        tmp = uploads / (name + ".part")
        remaining = length
        try:
            with open(tmp, "wb") as f:
                while remaining > 0:
                    chunk = self.rfile.read(min(1 << 20, remaining))
                    if not chunk:
                        break
                    f.write(chunk)
                    remaining -= len(chunk)
            if remaining != 0:
                tmp.unlink(missing_ok=True)
                return self._error(400, "La subida se interrumpió antes de terminar.")
            tmp.replace(dest)
        except Exception:
            tmp.unlink(missing_ok=True)
            raise
        ses["chat"] = dest
        ses["chat_name"] = name
        ses["result"] = None
        self._json(200, {"ok": True, "archivo": name, "bytes": length})

    def _content_length(self) -> int:
        try:
            return int(self.headers.get("Content-Length") or 0)
        except ValueError:
            return 0

    def _api_media(self, q: dict) -> None:
        sid = q.get("sid", "")
        ses = _get_session(sid)
        if not ses:
            self._discard_body(self._content_length())
            return self._error(400, "Sesión inválida o expirada.")
        length = self._content_length()
        if length <= 4:
            return self._error(400, "Lote de multimedia vacío.")
        if length > MAX_MEDIA_BATCH:
            self._discard_body(length)
            return self._error(413, "El lote de multimedia es demasiado grande.")
        try:
            hlen = int.from_bytes(self.rfile.read(4), "big")
            if hlen <= 0 or hlen > 2_000_000:
                self._discard_body(max(0, length - 4))
                return self._error(400, "Cabecera de lote inválida.")
            header = json.loads(self.rfile.read(hlen).decode("utf-8"))
            files = header.get("files", [])
            if not isinstance(files, list) or not files:
                self._discard_body(max(0, length - 4 - hlen))
                return self._error(400, "El lote no contiene archivos.")
        except Exception as e:
            self._discard_body(max(0, length - 4))
            return self._error(400, f"Lote inválido: {e}")

        media_dir = ses["dir"] / "media"
        media_dir.mkdir(parents=True, exist_ok=True)
        written = 0
        try:
            for item in files:
                name = _safe_name(item.get("name", ""))
                size = int(item.get("size", 0))
                if size < 0 or size > MAX_MEDIA_BATCH:
                    raise ValueError("Tamaño de archivo inválido.")
                target = media_dir / name
                # Evitar colisiones de nombres
                if target.exists():
                    stem, ext = os.path.splitext(name)
                    i = 2
                    while True:
                        cand = media_dir / f"{stem}_{i}{ext}"
                        if not cand.exists():
                            target = cand
                            break
                        i += 1
                remaining = size
                with open(target, "wb") as f:
                    while remaining > 0:
                        chunk = self.rfile.read(min(1 << 20, remaining))
                        if not chunk:
                            raise ValueError("Subida de multimedia interrumpida.")
                        f.write(chunk)
                        remaining -= len(chunk)
                written += 1
            ses["media_count"] = ses.get("media_count", 0) + written
        except Exception as e:
            return self._error(400, f"No se pudo guardar la multimedia: {e}")
        self._json(200, {"ok": True, "archivos": written, "total": ses["media_count"]})

    def _api_analizar(self, q: dict) -> None:
        sid = q.get("sid", "")
        ses = _get_session(sid)
        if not ses:
            self._error(400, "Sesión inválida o expirada.")
            self._discard_body(self._content_length())
            return
        try:
            body = self._read_json_body()
        except Exception as e:
            return self._error(400, f"Opciones inválidas: {e}")
        if not ses.get("chat"):
            return self._error(400, "Primero subí un archivo .txt o .zip.")
        if ses.get("analyzing"):
            return self._error(409, "Ya hay un análisis en curso para esta sesión.")

        # Opciones
        try:
            session_gap = float(body.get("session_gap", 60))
            if not (0 < session_gap <= 24 * 60):
                raise ValueError
        except Exception:
            return self._error(400, "El corte de sesión debe ser un número entre 0 y 1440 minutos.")
        date_order = body.get("date_order", "auto")
        if date_order not in ("auto", "dmy", "mdy"):
            return self._error(400, "Orden de fecha inválido.")
        try:
            max_png = int(body.get("max_stickers_png", 6))
            max_png = max(0, min(30, max_png))
        except Exception:
            max_png = 6

        chat_path: Path = ses["chat"]
        media_dir: Path = ses["dir"] / "media"

        ses["analyzing"] = True
        try:
            args = types.SimpleNamespace(
                date_order=date_order,
                session_gap=session_gap,
                no_stickers_png=(max_png == 0),
                max_stickers_png=max_png,
                out=None,
            )
            out_arg = str(ses["dir"] / "resultado")
            # Nos aseguramos de que el directorio de salida sea nuevo
            old_res = Path(out_arg)
            if old_res.exists():
                shutil.rmtree(old_res, ignore_errors=True)
            # Para .txt el chat está en la raíz de la sesión y la multimedia en
            # sesión/media/ (index_media es recursivo). Para .zip, unpack_input
            # extrae todo el contenido (chat + multimedia) y lo indexa igual.
            stats, out_dir, exported = core.run_analysis(chat_path, out_arg, args)
            ses["result"] = str(out_dir)
            summary = _summary_for_web(stats, sid)
            self._json(200, {"ok": True, "resumen": summary})
        except SystemExit as e:
            self._json(200, {"ok": False, "error": str(e) or "No se pudo analizar el chat."})
        except Exception as e:
            traceback.print_exc()
            self._json(500, {"ok": False, "error": f"Error inesperado al analizar: {e}"})
        finally:
            ses["analyzing"] = False


# --------------------------------------------------------------------------- #
#  Arranque del servidor
# --------------------------------------------------------------------------- #

class WebServer(ThreadingHTTPServer):
    daemon_threads = True
    allow_reuse_address = True


def _is_our_server(host: str, port: int) -> bool:
    try:
        with urllib.request.urlopen(f"http://{host}:{port}/api/salud", timeout=0.6) as r:
            data = json.loads(r.read().decode("utf-8"))
            return bool(data.get("ok") and data.get("app") == APP_NAME)
    except Exception:
        return False


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(
        prog="servidor_web.py",
        description=f"{APP_NAME} — versión web local (se abre en el navegador).",
    )
    parser.add_argument("--host", default="127.0.0.1", help="Host de escucha (por defecto 127.0.0.1).")
    parser.add_argument("--puerto", type=int, default=8765, help="Puerto (por defecto 8765).")
    parser.add_argument("--no-abrir", action="store_true", help="No abrir el navegador automáticamente.")
    parser.add_argument("--version", action="version", version=f"{APP_NAME} Web {VERSION}")
    args = parser.parse_args(argv)

    if not INDEX_HTML.is_file():
        print(f"Falta el archivo de la interfaz: {INDEX_HTML}", file=sys.stderr)
        return 1

    host = args.host
    port = args.puerto
    httpd = None
    chosen = port
    for p in range(port, port + 25):
        if _is_our_server(host, p):
            url = f"http://{host}:{p}/"
            print(f"Ya había una instancia corriendo en {url}")
            if not args.no_abrir:
                try:
                    webbrowser.open(url)
                except Exception:
                    pass
            return 0
        try:
            httpd = WebServer((host, p), Handler)
            chosen = p
            break
        except OSError:
            continue
    if httpd is None:
        print("No encontré un puerto libre para levantar el servidor.", file=sys.stderr)
        return 1

    url = f"http://{host}:{chosen}/"
    print("=" * 62)
    print(f"  {APP_NAME} — versión web")
    print("=" * 62)
    print(f"  Abrí esta dirección en tu navegador:\n    {url}")
    print("  Para detener el servidor: Ctrl+C en esta terminal")
    print("  (o el botón «Apagar servidor» al pie de la página).")
    print("=" * 62)

    if not args.no_abrir:
        try:
            webbrowser.open(url)
        except Exception:
            pass

    try:
        httpd.serve_forever(poll_interval=0.25)
    except KeyboardInterrupt:
        print("\nCerrando servidor…")
    finally:
        try:
            httpd.server_close()
        except Exception:
            pass
        shutil.rmtree(ROOT_TMP, ignore_errors=True)
        print("Listo.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
