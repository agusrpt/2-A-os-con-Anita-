#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
WhatsApp Chat Stats
===================
Analiza CUALQUIER export de chat de WhatsApp (.txt o .zip) y genera un informe
completo en Markdown + JSON con estadísticas, stickers más usados, datos
curiosos y preguntas sugeridas para jugar.

Uso:
    python3 whatsapp_stats.py "Chat de WhatsApp con alguien.txt"
    python3 whatsapp_stats.py "export.zip" -o "salida"
    python3 whatsapp_stats.py                # abre selector (zenity) o menú

Sin dependencias externas (solo librería estándar de Python 3).
Opcional: ffmpeg / ImageMagick para exportar los stickers top como PNG.
"""

from __future__ import annotations

import argparse
import base64
import hashlib
import html as html_lib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unicodedata
import zipfile
from collections import Counter, defaultdict
from datetime import datetime, date
from pathlib import Path

APP_NAME = "WhatsApp Chat Stats"
VERSION = "1.0.0"

# --------------------------------------------------------------------------- #
#  Expresiones regulares y constantes
# --------------------------------------------------------------------------- #

EXTS = (
    "jpg|jpeg|png|webp|gif|bmp|heic|mp4|3gp|mov|mkv|avi|webm|opus|ogg|oga|m4a|"
    "mp3|aac|amr|wav|pdf|docx?|xlsx?|pptx?|txt|csv|zip|rar|7z|apk|exe|dll|vcf|"
    "vcard|sdocx|enc|was"
)

TS_ANDROID = re.compile(
    r"^(?P<d>\d{1,2})[/.\-](?P<mo>\d{1,2})[/.\-](?P<y>\d{2,4}),?\s+"
    r"(?P<h>\d{1,2}):(?P<mi>\d{2})(?::(?P<s>\d{2}))?"
    r"(?:\s*(?P<ampm>[ap])\s*\.?\s*m\s*\.?)?"
    r"\s*[-\u2013\u2014]\s*(?P<rest>.*)$",
    re.I,
)

TS_IOS = re.compile(
    r"^\[(?P<d>\d{1,2})[/.\-](?P<mo>\d{1,2})[/.\-](?P<y>\d{2,4}),?\s+"
    r"(?P<h>\d{1,2}):(?P<mi>\d{2})(?::(?P<s>\d{2}))?"
    r"(?:\s*(?P<ampm>[ap])\.?\s*m\.?)?\]\s*(?P<rest>.*)$",
    re.I,
)

AUTHOR_RE = re.compile(r"^([^:\n]{1,80}): (.*)$", re.S)

ATT_LRM = re.compile(
    r"\u200e([^\u200e\n]+?\.(?:" + EXTS + r"))\s*"
    r"\((?:archivo adjunto|file attached|adjunto)\)",
    re.I,
)
ATT_PLAIN = re.compile(
    r"(?:^|\n)\s*([^\n]+?\.(?:" + EXTS + r"))\s*"
    r"\((?:archivo adjunto|file attached|adjunto)\)",
    re.I,
)
ATT_IOS = re.compile(r"<attached:\s*([^>\n]+?)\s*>", re.I)
ATT_RAW_FALLBACK = re.compile(
    r"(?:\u200e)?([^\s\u200e]+?\.(?:" + EXTS + r"))\s*"
    r"\((?:archivo adjunto|file attached|adjunto)\)",
    re.I,
)

OMIT_RE = re.compile(
    r"<?\b(?:multimedia|media|archivo|imagen|image|sticker|audio|video|gif|"
    r"documento|document)\s+(?:omitid[oa]|omitted)\b>?",
    re.I,
)
DELETED_RE = re.compile(
    r"(?:Se elimin[oó] este mensaje\.?|This message was deleted\.?|"
    r"You deleted this message\.?|Eliminaste este mensaje\.?)",
    re.I,
)
EDITED_RE = re.compile(
    r"(?:<Se edit[oó] este mensaje\.?>|Se edit[oó] este mensaje\.?|"
    r"<This message was edited>|This message was edited\.?|"
    r"\(editado\)|\(edited\))",
    re.I,
)

EMOJI = re.compile(
    r"(?:[\U0001F1E6-\U0001F1FF]{2})"
    r"|(?:[\U0001F000-\U0001FAFF\U00002600-\U000027BF\U00002B00-\U00002BFF"
    r"\U00002190-\U000021FF]\ufe0f?(?:\U0001F3FB-\U0001F3FF)?"
    r"(?:\u200D[\U0001F000-\U0001FAFF\U00002600-\U000027BF]"
    r"\ufe0f?(?:\U0001F3FB-\U0001F3FF)?)*\ufe0f?)"
)

LAUGH_RE = re.compile(
    r"(?:[ja]?j[aeiou]?){2,}|(?:js){2,}|(?:j[aeiou]s?){3,}|(?:aj){2,}"
    r"|(?:h[ae]){2,}|\blol\b|\blmao\b|\bxd+\b",
    re.I,
)

WORD_RE = re.compile(r"[a-z0-9ñ]+")

SYS_MARKERS = (
    "los mensajes y las llamadas",
    "messages and calls are end-to-end encrypted",
    "es un contacto",
    "is a contact",
    "fijó un mensaje",
    "pinned a message",
    "bloqueaste a esta persona",
    "you blocked this contact",
    "programaste un mensaje",
    "meta solo podrá leer",
    "meta can only read",
    "cambió el asunto",
    "changed the subject",
    "cambió el número",
    "changed their phone number",
    "cambió su nombre",
    "changed their name",
    "se unió",
    "joined using this group",
    "añadió a",
    "added ",
    "salió del grupo",
    "left the group",
    "creó el grupo",
    "created group",
    "eliminó este mensaje",
    "deleted this message",
    "activó los mensajes",
    "desactivó los mensajes",
    "disappearing",
    "cifrado de extremo a extremo",
    "end-to-end encrypted",
    "código de seguridad",
    "security code",
    "cambió al modo",
    "este chat es con una cuenta",
    "this chat is with a business account",
    "mensajes temporales",
    "esperando este mensaje",
    "waiting for this message",
    "no se pudo",
    "no pudimos",
    "ahora puedes",
    "ahora podés",
    "ya no tienes",
    "bloqueó a este contacto",
    "blocked this contact",
)

STOP = set("""
a al algo algun alguna algunas alguno algunos ante antes aquel aquella aquellas
aquellos aqui asi aun aunque cada casi como con contra cual cuales cuando de del
desde donde dos el ella ellas ello ellos en entre era eran eres es esa esas ese
eso esos esta estaba estado estan estar estas este esto estos estoy fue fueron
ha habia han has hasta hay he la las le les lo los mas me mi mis mucho muy nada
ni no nos nosotros nuestra nuestro o os otra otro para pero poco por porque que
quien se sea segun ser si sin sobre solo son su sus tambien tan te ti tiene tienen
todo todos tu tus un una unas uno unos vos vosotros y ya yo
q xq x qe pq xk xd xdd xddd d t m re osea o sea tipo cosa cosas ahi bue bueno buen
sipi oka okey
the and you i to of in it is that for on with as be are was were this but have
has had not or at from by an they we he she his her their them my your do does
did done so if then than too very just can will would could should about into
over after before up down out off again more most some any all yes yeah yep nope
lol haha
""".split())

PHRASES = {
    "te amo": r"\bte\s+amo\b",
    "te amo (variantes: te amooo, t amo...)": r"\b(?:te|t)\s*am+o+\b|\bteamo+\b",
    "te quiero": r"\bte\s+quiero\b",
    "te extraño": r"\bte\s+extra[nñ]o\b",
    "amor": r"\bamor\b",
    "bebé": r"\bbeb[eé]\b",
    "gordo/a": r"\bgord[oa]\b",
    "lindo/a": r"\blind[oa]\b",
    "hermosa/o": r"\bhermos[oa]\b",
    "bonita/o": r"\bbonit[oa]\b",
    "preciosa/o": r"\bprecios[oa]\b",
    "gracias": r"\bgracias\b",
    "perdón": r"\bperd[oó]n\b",
    "muak": r"\bmuak+\b",
    "dale": r"\bdale\b",
    "dios": r"\bdios\b",
    "jaja (risa)": r"\bj+a+j+a+\b",
    "lpm": r"\blpm\b",
    "tkm": r"\btkm\b",
    "boludo/a": r"\bbolud[oa]\b",
    "buenas noches": r"\bbuenas\s+noches\b",
    "buen día": r"\bbuen\s+d[ií]a\b",
    "hola": r"\bhola\b",
    "ok/oki": r"\bok(?:i|ey)?\b",
    "mate": r"\bmate\b",
    "gato/a": r"\bgat[oa]s?\b",
    "michi/s": r"\bmich[is]+\b",
    "i love you": r"\bi\s+love\s+you\b",
    "love": r"\blove\b",
    "thanks": r"\bthanks?\b",
    "sorry": r"\bsorry\b",
    "good night": r"\bgood\s+night\b",
    "hello/hi": r"\b(?:hello|hi)\b",
}
PHRASE_RES = [(name, re.compile(pat, re.I)) for name, pat in PHRASES.items()]
TEAMO_RE = re.compile(r"\b(?:te|t)\s*am+o+\b|\bteamo+\b", re.I)


# --------------------------------------------------------------------------- #
#  Utilidades
# --------------------------------------------------------------------------- #

def fmt(n) -> str:
    """Número con separador de miles estilo es-AR."""
    try:
        n = int(n)
    except Exception:
        return str(n)
    return f"{n:,}".replace(",", ".")


def pct(a, b, dec=1) -> str:
    if not b:
        return "0"
    s = f"{100.0 * a / b:.{dec}f}"
    return s.replace(".", ",")


def dec(x, n=1) -> str:
    s = f"{float(x):.{n}f}"
    return s.replace(".", ",")


def human_duration(seconds) -> str:
    seconds = float(seconds or 0)
    if seconds < 1:
        return "menos de 1 s"
    seconds = int(round(seconds))
    h, rem = divmod(seconds, 3600)
    m, s = divmod(rem, 60)
    parts = []
    if h:
        parts.append(f"{h} h")
    if m:
        parts.append(f"{m} min")
    if s and not h:
        parts.append(f"{s} s")
    return " ".join(parts) or "0 s"


def strip_accents(s: str) -> str:
    s = s.replace("ñ", "\u0001").replace("Ñ", "\u0001")
    s = "".join(c for c in unicodedata.normalize("NFD", s)
                if unicodedata.category(c) != "Mn")
    return s.replace("\u0001", "ñ").lower()


def tokenize(text: str):
    return WORD_RE.findall(strip_accents(text))


def md_cell(s, limit=None) -> str:
    s = str(s).replace("|", "\\|").replace("\n", " ")
    s = re.sub(r"\s+", " ", s).strip()
    if limit and len(s) > limit:
        s = s[:limit - 1] + "…"
    return s


def safe_filename(s: str, maxlen: int = 80) -> str:
    s = re.sub(r'[\\/:*?"<>|\x00-\x1f]', "", s).strip(" .")
    s = re.sub(r"\s+", " ", s)
    return (s[:maxlen].rstrip(" .") or "chat")


def unique_dir(path: Path) -> Path:
    if not path.exists():
        return path
    i = 2
    while True:
        cand = path.with_name(f"{path.name} ({i})")
        if not cand.exists():
            return cand
        i += 1


def plain(o):
    """Convierte a tipos serializables en JSON."""
    if isinstance(o, dict):
        return {str(k): plain(v) for k, v in o.items()}
    if isinstance(o, (list, tuple, set)):
        return [plain(v) for v in o]
    if isinstance(o, (datetime, date)):
        return o.isoformat()
    if isinstance(o, Counter):
        return {str(k): plain(v) for k, v in o.items()}
    return o


# --------------------------------------------------------------------------- #
#  Entrada: .txt o .zip
# --------------------------------------------------------------------------- #

def read_lines(path: Path):
    raw = path.read_bytes()
    for enc in ("utf-8-sig", "utf-8", "cp1252", "latin-1"):
        try:
            text = raw.decode(enc)
            break
        except UnicodeDecodeError:
            continue
    else:
        text = raw.decode("utf-8", errors="replace")
    return text.splitlines()


def looks_like_whatsapp(path: Path) -> bool:
    try:
        with path.open("rb") as f:
            chunk = f.read(200_000)
        s = chunk.decode("utf-8", errors="ignore")
        return bool(TS_ANDROID.search(s) or TS_IOS.search(s) or " - " in s)
    except Exception:
        return False


def unpack_input(path: Path):
    """
    Devuelve (chat_txt, media_dir, cleanup_dir, source_path, title).
    Si es .zip lo extrae a un directorio temporal.
    """
    path = path.expanduser().resolve()
    if path.is_dir():
        cands = [p for p in path.iterdir()
                 if p.is_file() and p.suffix.lower() in (".txt", ".zip")]
        chats = [p for p in cands if p.suffix.lower() == ".txt"
                 and looks_like_whatsapp(p)]
        if not chats:
            zips = [p for p in cands if p.suffix.lower() == ".zip"]
            if len(zips) == 1:
                return unpack_input(zips[0])
            raise SystemExit(f"No encontré un chat de WhatsApp dentro de {path}")
        if len(chats) > 1:
            chats.sort(key=lambda p: p.stat().st_size, reverse=True)
            print(f"[i] Hay varios .txt; uso el más grande: {chats[0].name}")
        return unpack_input(chats[0])

    if path.suffix.lower() == ".zip":
        tmp = Path(tempfile.mkdtemp(prefix="wa_chat_"))
        with zipfile.ZipFile(path) as zf:
            for info in zf.infolist():
                # evitar path traversal
                name = info.filename.replace("\\", "/")
                parts = [p for p in name.split("/") if p not in ("", ".", "..")]
                if not parts:
                    continue
                dest = tmp.joinpath(*parts)
                if info.is_dir():
                    dest.mkdir(parents=True, exist_ok=True)
                else:
                    dest.parent.mkdir(parents=True, exist_ok=True)
                    with zf.open(info) as src, open(dest, "wb") as dst:
                        shutil.copyfileobj(src, dst)
        txts = [p for p in tmp.rglob("*.txt")
                if p.is_file() and p.stat().st_size > 100 and looks_like_whatsapp(p)]
        if not txts:
            txts = [p for p in tmp.rglob("*.txt") if p.is_file()]
        if not txts:
            raise SystemExit(f"El ZIP {path.name} no contiene ningún .txt de chat.")
        txts.sort(key=lambda p: p.stat().st_size, reverse=True)
        chat_path = txts[0]
        title = path.stem
        return chat_path, tmp, tmp, path, title

    if not path.exists():
        raise SystemExit(f"No existe el archivo: {path}")
    if path.suffix.lower() != ".txt":
        raise SystemExit("El archivo debe ser un .txt exportado por WhatsApp o un .zip.")
    return path, path.parent, None, path, path.stem


def choose_file_gui():
    """Selector de archivos con zenity. Devuelve Path o None."""
    start = Path.home() / "Descargas"
    if not start.exists():
        start = Path.home()
    cmd = [
        "zenity", "--file-selection",
        "--title=Elegí el chat de WhatsApp (.txt o .zip)",
        f"--filename={start}/",
        "--file-filter=Chats de WhatsApp (*.txt *.zip) | *.txt *.zip",
        "--file-filter=Todos los archivos | *",
    ]
    try:
        r = subprocess.run(cmd, capture_output=True, text=True)
    except Exception:
        return None
    if r.returncode != 0:
        return None
    p = r.stdout.strip()
    return Path(p) if p else None


def choose_file_cli():
    """Menú simple listando posibles exports en Descargas / directorio actual."""
    dirs = []
    for d in (Path.cwd(), Path.home() / "Descargas", Path.home() / "Downloads"):
        if d.exists() and d not in dirs:
            dirs.append(d)
    seen = set()
    cands = []
    for d in dirs:
        try:
            items = sorted(d.iterdir(), key=lambda p: p.stat().st_mtime, reverse=True)
        except Exception:
            continue
        for p in items:
            if not p.is_file():
                continue
            suf = p.suffix.lower()
            if suf == ".zip" or (suf == ".txt" and p.stat().st_size > 500):
                rp = p.resolve()
                if rp not in seen:
                    seen.add(rp)
                    cands.append(p)
    if not sys.stdin.isatty():
        return None
    if cands:
        print("\nPosibles chats encontrados:")
        for i, p in enumerate(cands[:15], 1):
            mb = p.stat().st_size / 1_048_576
            print(f"  {i:2d}) {p.name}  ({mb:.1f} MB)")
        print("  0) Escribir otra ruta")
        try:
            ans = input("\nElegí un número (o Enter para 0): ").strip()
        except EOFError:
            ans = ""
        if ans.isdigit() and 1 <= int(ans) <= min(15, len(cands)):
            return cands[int(ans) - 1]
    try:
        raw = input("Ruta del chat de WhatsApp (.txt o .zip): ").strip().strip('"').strip("'")
    except EOFError:
        raw = ""
    return Path(raw).expanduser() if raw else None


# --------------------------------------------------------------------------- #
#  Parseo del chat
# --------------------------------------------------------------------------- #

def clean_leading(line: str) -> str:
    return line.lstrip("\ufeff\u200e\u200f")


def match_ts(line: str):
    s = clean_leading(line)
    m = TS_ANDROID.match(s)
    if m:
        return m
    return TS_IOS.match(s)


def detect_date_order(lines) -> str:
    dmy = mdy = False
    seen = 0
    for line in lines:
        m = match_ts(line)
        if not m:
            continue
        try:
            d, mo = int(m.group("d")), int(m.group("mo"))
        except Exception:
            continue
        if d > 12:
            dmy = True
        if mo > 12:
            mdy = True
        seen += 1
        if seen >= 3000 or (dmy or mdy):
            if dmy or mdy:
                break
    if mdy and not dmy:
        return "mdy"
    return "dmy"


def build_dt(m, order: str):
    y = int(m.group("y"))
    if y < 100:
        y += 2000 if y < 70 else 1900
    d, mo = int(m.group("d")), int(m.group("mo"))
    if order == "mdy":
        d, mo = mo, d
    h, mi = int(m.group("h")), int(m.group("mi"))
    sec = int(m.group("s") or 0)
    ap = (m.group("ampm") or "").lower()
    if ap == "p" and h != 12:
        h += 12
    elif ap == "a" and h == 12:
        h = 0
    try:
        return datetime(y, mo, d, h, mi, sec)
    except ValueError:
        return None


def is_system_text(s: str) -> bool:
    low = s.lower()
    return any(k in low for k in SYS_MARKERS)


def extract_attachments(text: str):
    tokens = []
    spans = []
    for rx in (ATT_LRM, ATT_IOS):
        for m in rx.finditer(text):
            tok = m.group(1).strip()
            if tok:
                tokens.append(tok)
                spans.append((m.start(), m.end()))
    # fallback solo si no hubo nada (p. ej. exports sin LRM)
    if not tokens:
        for m in ATT_PLAIN.finditer(text):
            tok = m.group(1).strip()
            if tok:
                tokens.append(tok)
                spans.append((m.start(), m.end()))
    if not tokens:
        for m in ATT_RAW_FALLBACK.finditer(text):
            tok = m.group(1).strip()
            if tok:
                tokens.append(tok)
                spans.append((m.start(), m.end()))
    return tokens


def classify_attachment(name: str) -> str:
    base = os.path.basename(name.replace("\\", "/")).strip()
    low = base.lower()
    ext = low.rsplit(".", 1)[-1] if "." in low else ""
    if ext == "webp" or ("sticker" in low and ext in ("jpg", "jpeg", "png", "gif")):
        return "sticker"
    if ext in ("jpg", "jpeg", "png", "gif", "bmp", "heic"):
        return "image"
    if ext in ("mp4", "3gp", "mov", "mkv", "avi", "webm"):
        return "video"
    if ext in ("opus", "ogg", "oga", "m4a", "mp3", "aac", "amr", "wav") or \
            low.startswith(("ptt-", "aud-")):
        return "audio"
    return "doc"


def parse_chat(lines, date_order: str = "auto"):
    if date_order == "auto":
        date_order = detect_date_order(lines)

    msgs = []
    system = []
    cur = None
    bad = 0

    for raw_line in lines:
        line = raw_line.rstrip("\r\n")
        m = match_ts(line)
        if m:
            dt = build_dt(m, date_order)
            if dt is None:
                if cur is not None:
                    cur["text"] += "\n" + line
                else:
                    bad += 1
                continue
            rest = m.group("rest")
            am = AUTHOR_RE.match(rest)
            sysflag = False
            if not am or rest.startswith("\u200e") or clean_leading(rest).startswith("\u200e"):
                sysflag = True
            elif is_system_text(am.group(1)):
                sysflag = True
            if sysflag:
                system.append((dt, rest))
                cur = None
                continue
            author, text = am.group(1).strip(), am.group(2)
            cur = {"dt": dt, "author": author, "text": text}
            msgs.append(cur)
        else:
            if cur is not None:
                cur["text"] += "\n" + line
            else:
                bad += 1

    # clasificar cada mensaje
    for msg in msgs:
        raw = msg["text"]
        atts = extract_attachments(raw)
        stickers, images, videos, audios, docs = [], [], [], [], []
        for tok in atts:
            kind = classify_attachment(tok)
            if kind == "sticker":
                stickers.append(os.path.basename(tok.replace("\\", "/")))
            elif kind == "image":
                images.append(os.path.basename(tok.replace("\\", "/")))
            elif kind == "video":
                videos.append(os.path.basename(tok.replace("\\", "/")))
            elif kind == "audio":
                audios.append(os.path.basename(tok.replace("\\", "/")))
            else:
                docs.append(tok)

        clean = raw
        # quitar adjuntos
        for rx in (ATT_LRM, ATT_IOS, ATT_PLAIN, ATT_RAW_FALLBACK):
            clean = rx.sub(" ", clean)
        clean = OMIT_RE.sub(" ", clean)
        clean = EDITED_RE.sub(" ", clean)
        clean = DELETED_RE.sub(" ", clean)
        clean = re.sub(r"[\u200e\u200f\u202a-\u202e\ufeff]", "", clean)
        clean = re.sub(r"\s+", " ", clean).strip()

        msg["sticker"] = stickers
        msg["image"] = images
        msg["video"] = videos
        msg["audio"] = audios
        msg["doc"] = docs
        msg["omitted"] = bool(OMIT_RE.search(raw))
        msg["deleted"] = bool(DELETED_RE.search(raw))
        msg["edited"] = bool(EDITED_RE.search(raw))
        msg["clean"] = clean
        msg["media"] = bool(atts or msg["omitted"] or msg["deleted"])

    return msgs, system, bad, date_order


# --------------------------------------------------------------------------- #
#  Estadísticas
# --------------------------------------------------------------------------- #

def median_sorted(v):
    if not v:
        return 0.0
    n = len(v)
    if n % 2:
        return float(v[n // 2])
    return (v[n // 2 - 1] + v[n // 2]) / 2.0


def index_media(media_dir: Path) -> dict:
    """Indexa archivos multimedia por nombre base (también en subcarpetas)."""
    idx = {}
    try:
        for root, _dirs, files in os.walk(media_dir):
            for name in files:
                idx.setdefault(name, os.path.join(root, name))
    except Exception:
        pass
    return idx


def file_md5(path: str) -> str:
    try:
        h = hashlib.md5()
        with open(path, "rb") as f:
            for chunk in iter(lambda: f.read(1 << 16), b""):
                h.update(chunk)
        return h.hexdigest()
    except Exception:
        return ""


def compute_stats(msgs, system, bad, meta, media_dir: Path, session_gap_min=60):
    stats = {}
    stats["meta"] = meta
    stats["mensajes_totales"] = len(msgs)
    stats["lineas_sistema"] = len(system)
    stats["lineas_no_reconocidas"] = bad

    if not msgs:
        raise SystemExit("No se encontraron mensajes de usuarios en el archivo.")

    order = [a for a, _ in Counter(m["author"] for m in msgs).most_common()]
    by = defaultdict(list)
    for m in msgs:
        by[m["author"]].append(m)

    first = min(m["dt"] for m in msgs)
    last = max(m["dt"] for m in msgs)
    days = (last.date() - first.date()).days + 1

    stats["primer_mensaje"] = first.isoformat()
    stats["ultimo_mensaje"] = last.isoformat()
    stats["dias_calendario"] = days
    stats["primer_mensaje_texto"] = {"fecha": first.isoformat(),
                                     "autor": msgs[0]["author"],
                                     "texto": msgs[0]["clean"][:200]}
    stats["ultimo_mensaje_texto"] = {"fecha": last.isoformat(),
                                     "autor": msgs[-1]["author"],
                                     "texto": msgs[-1]["clean"][:200]}

    # ---------------- por autor
    autores = {}
    for a in order:
        lst = by[a]
        wc = sum(len(tokenize(m["clean"])) for m in lst)
        cc = sum(len(m["clean"]) for m in lst)
        autores[a] = {
            "mensajes": len(lst),
            "porcentaje": round(100 * len(lst) / len(msgs), 2),
            "palabras": wc,
            "caracteres": cc,
            "prom_palabras": round(wc / len(lst), 2),
            "prom_caracteres": round(cc / len(lst), 1),
            "preguntas": sum(1 for m in lst if "?" in m["clean"] or "¿" in m["clean"]),
            "exclamaciones": sum(1 for m in lst if "!" in m["clean"] or "¡" in m["clean"]),
            "mayusculas": sum(1 for m in lst if re.search(r"[A-ZÁÉÍÓÚÑÜ]{4,}", m["clean"])),
            "solo_emoji": sum(1 for m in lst if m["clean"] and not WORD_RE.search(strip_accents(m["clean"])) and EMOJI.search(m["clean"])),
            "stickers": sum(len(m["sticker"]) for m in lst),
            "imagenes": sum(len(m["image"]) for m in lst),
            "videos": sum(len(m["video"]) for m in lst),
            "audios": sum(len(m["audio"]) for m in lst),
            "documentos": sum(len(m["doc"]) for m in lst),
            "omitidos": sum(1 for m in lst if m["omitted"]),
            "eliminados": sum(1 for m in lst if m["deleted"]),
            "editados": sum(1 for m in lst if m["edited"]),
            "emojis": sum(len(EMOJI.findall(m["clean"])) for m in lst),
            "risas": sum(1 for m in lst if LAUGH_RE.search(m["clean"])),
        }
    stats["autores"] = autores
    stats["orden_autores"] = order

    # ---------------- tiempo
    per_day = Counter(m["dt"].date() for m in msgs)
    per_month = Counter(f"{m['dt'].year}-{m['dt'].month:02d}" for m in msgs)
    per_year = Counter(m["dt"].year for m in msgs)
    per_hour = Counter(m["dt"].hour for m in msgs)
    per_wd = Counter(m["dt"].weekday() for m in msgs)
    per_year_author = defaultdict(Counter)
    per_day_author = defaultdict(Counter)
    per_hour_author = defaultdict(Counter)
    for m in msgs:
        per_year_author[str(m["dt"].year)][m["author"]] += 1
        per_day_author[m["author"]][m["dt"].date()] += 1
        per_hour_author[m["author"]][m["dt"].hour] += 1

    stats["dias_activos"] = len(per_day)
    stats["prom_mensajes_por_dia_activo"] = round(len(msgs) / len(per_day), 1)
    stats["top_dias"] = [[d.isoformat(), c] for d, c in per_day.most_common(10)]
    stats["por_mes"] = dict(sorted(per_month.items()))
    stats["por_anio"] = {str(k): v for k, v in sorted(per_year.items())}
    stats["por_anio_autor"] = {y: dict(c) for y, c in sorted(per_year_author.items())}
    stats["por_hora"] = {str(h): per_hour.get(h, 0) for h in range(24)}
    stats["por_dia_semana"] = {str(d): per_wd.get(d, 0) for d in range(7)}
    stats["top_dias_autor"] = {
        a: [[d.isoformat(), c] for d, c in per_day_author[a].most_common(5)]
        for a in order
    }
    stats["top_horas_autor"] = {
        a: sorted(per_hour_author[a].items(), key=lambda x: -x[1])[:5]
        for a in order
    }

    # rachas
    dset = sorted(per_day)
    streaks = []
    cur = [dset[0]]
    for d in dset[1:]:
        if (d - cur[-1]).days == 1:
            cur.append(d)
        else:
            streaks.append(cur)
            cur = [d]
    streaks.append(cur)
    streaks_sorted = sorted(streaks, key=len, reverse=True)
    stats["racha_max_dias"] = len(streaks_sorted[0])
    stats["racha_max_rango"] = [streaks_sorted[0][0].isoformat(),
                                streaks_sorted[0][-1].isoformat()]
    stats["racha_actual"] = len(streaks[-1]) if streaks[-1][-1] == dset[-1] else 0
    stats["top_rachas"] = [[len(s), s[0].isoformat(), s[-1].isoformat()]
                           for s in streaks_sorted[:5]]

    # gaps
    gaps = []
    for a_, b_ in zip(msgs, msgs[1:]):
        dt = (b_["dt"] - a_["dt"]).total_seconds()
        if dt > 0:
            gaps.append((dt, a_, b_))
    gaps.sort(key=lambda x: -x[0])
    stats["top_silencios"] = [{
        "horas": round(g[0] / 3600, 1),
        "desde": g[1]["dt"].isoformat(),
        "hasta": g[2]["dt"].isoformat(),
        "autor_antes": g[1]["author"],
        "autor_despues": g[2]["author"],
    } for g in gaps[:5]]

    # sesiones
    gap_sec = session_gap_min * 60
    sessions = []
    s = [msgs[0]]
    for a_, b_ in zip(msgs, msgs[1:]):
        if (b_["dt"] - a_["dt"]).total_seconds() > gap_sec:
            sessions.append(s)
            s = [b_]
        else:
            s.append(b_)
    sessions.append(s)
    sess_info = sorted(
        [((x[-1]["dt"] - x[0]["dt"]).total_seconds() / 60.0, x) for x in sessions],
        key=lambda t: -t[0],
    )
    stats["sesiones"] = len(sessions)
    stats["sesion_prom_min"] = round(sum(d for d, _ in sess_info) / len(sess_info), 1)
    stats["sesion_max"] = {
        "minutos": round(sess_info[0][0]),
        "inicio": sess_info[0][1][0]["dt"].isoformat(),
        "fin": sess_info[0][1][-1]["dt"].isoformat(),
        "mensajes": len(sess_info[0][1]),
    }
    stats["sesion_max_mensajes"] = max(len(x) for x in sessions)

    # tiempos de respuesta
    rt = defaultdict(list)
    for a_, b_ in zip(msgs, msgs[1:]):
        if a_["author"] != b_["author"]:
            dt = (b_["dt"] - a_["dt"]).total_seconds()
            if 0 <= dt <= 12 * 3600:
                rt[b_["author"]].append(dt)
    stats["tiempo_respuesta"] = {}
    for a in order:
        v = sorted(rt.get(a, []))
        if not v:
            stats["tiempo_respuesta"][a] = {
                "respuestas": 0, "mediana_s": 0, "promedio_s": 0,
                "pct_30s": 0, "pct_1min": 0, "pct_5min": 0,
            }
            continue
        stats["tiempo_respuesta"][a] = {
            "respuestas": len(v),
            "mediana_s": round(median_sorted(v), 1),
            "promedio_s": round(sum(v) / len(v), 1),
            "pct_30s": round(100 * sum(1 for x in v if x < 30) / len(v), 1),
            "pct_1min": round(100 * sum(1 for x in v if x < 60) / len(v), 1),
            "pct_5min": round(100 * sum(1 for x in v if x < 300) / len(v), 1),
        }

    # quién inicia tras > 6 h
    initiators = Counter()
    for a_, b_ in zip(msgs, msgs[1:]):
        if (b_["dt"] - a_["dt"]).total_seconds() > 6 * 3600:
            initiators[b_["author"]] += 1
    stats["inicia_conversacion"] = dict(initiators)

    # primer / último mensaje del día
    first_of_day = {}
    last_of_day = {}
    for m in msgs:
        d = m["dt"].date()
        first_of_day.setdefault(d, m["author"])
        last_of_day[d] = m["author"]
    stats["primer_mensaje_del_dia"] = dict(Counter(first_of_day.values()))
    stats["ultimo_mensaje_del_dia"] = dict(Counter(last_of_day.values()))

    # nocturnos
    night = sum(1 for m in msgs if m["dt"].hour >= 22 or m["dt"].hour < 5)
    stats["pct_nocturno_22_5"] = round(100 * night / len(msgs), 1)

    # ---------------- palabras
    all_words = Counter()
    words_author = defaultdict(Counter)
    bi = Counter()
    for m in msgs:
        ws = tokenize(m["clean"])
        all_words.update(ws)
        words_author[m["author"]].update(ws)
        wsf = [w for w in ws if w not in STOP]
        for x, y in zip(wsf, wsf[1:]):
            bi[(x, y)] += 1

    stats["palabras_totales"] = sum(all_words.values())
    stats["palabras_unicas"] = len(all_words)
    stats["top_palabras_raw"] = all_words.most_common(30)
    stats["top_palabras_sin_stop"] = [
        [w, c] for w, c in all_words.most_common(600) if w not in STOP
    ][:30]
    stats["top_palabras_autor"] = {a: words_author[a].most_common(15) for a in order}
    stats["top_palabras_autor_sin_stop"] = {
        a: [[w, n] for w, n in words_author[a].most_common(800) if w not in STOP][:20]
        for a in order
    }
    stats["top_bigramas"] = [[" ".join(k), v] for k, v in bi.most_common(20)]

    # ---------------- emojis
    em = Counter()
    em_author = defaultdict(Counter)
    for m in msgs:
        es = [e.replace("\ufe0f", "") for e in EMOJI.findall(m["clean"])]
        em.update(es)
        em_author[m["author"]].update(es)
    stats["top_emojis"] = em.most_common(25)
    stats["emojis_unicos"] = len(em)
    stats["top_emojis_autor"] = {a: em_author[a].most_common(10) for a in order}

    # ---------------- risas
    laugh_msgs = [m for m in msgs if LAUGH_RE.search(m["clean"])]
    stats["risas"] = {
        "mensajes_con_risa": len(laugh_msgs),
        "por_autor": {a: autores[a]["risas"] for a in order},
        "top_formas": [[x.lower(), n] for x, n in Counter(
            LAUGH_RE.search(m["clean"]).group(0).lower()
            for m in laugh_msgs if LAUGH_RE.search(m["clean"])
        ).most_common(15)],
    }

    # ---------------- frases
    phrase_stats = {}
    for name, rx in PHRASE_RES:
        per_a = {a: sum(len(rx.findall(m["clean"])) for m in by[a]) for a in order}
        total = sum(per_a.values())
        if total:
            phrase_stats[name] = {"total": total, "por_autor": per_a}
    stats["frases"] = dict(sorted(phrase_stats.items(), key=lambda kv: -kv[1]["total"]))

    first_love = next((m for m in msgs if TEAMO_RE.search(m["clean"])), None)
    stats["primer_te_amo"] = {
        "fecha": first_love["dt"].isoformat(),
        "autor": first_love["author"],
        "texto": first_love["clean"][:160],
    } if first_love else None
    stats["te_amo_variantes"] = {
        "total": sum(len(TEAMO_RE.findall(m["clean"])) for m in msgs),
        "por_autor": {a: sum(len(TEAMO_RE.findall(m["clean"])) for m in by[a])
                      for a in order},
    }

    # ---------------- stickers (por archivo + hash de contenido)
    stk_counter = Counter()
    stk_author = defaultdict(Counter)
    for m in msgs:
        for s_ in m["sticker"]:
            stk_counter[s_] += 1
            stk_author[m["author"]][s_] += 1

    media_idx = index_media(media_dir) if media_dir else {}
    hashes = {}
    for name in stk_counter:
        path = media_idx.get(os.path.basename(name))
        if path:
            h = file_md5(path)
            if h:
                hashes[name] = h

    groups = defaultdict(lambda: {"names": [], "count": 0, "authors": Counter(),
                                  "has_hash": False})
    for name, c in stk_counter.items():
        key = hashes.get(name) or ("file:" + name)
        g = groups[key]
        g["names"].append(name)
        g["count"] += c
        g["has_hash"] = key in hashes
        for a in order:
            if stk_author[a].get(name):
                g["authors"][a] += stk_author[a][name]

    def display_name(g):
        for n in g["names"]:
            if n in hashes:
                return n
        return g["names"][0]

    ranked_keys = sorted(groups.keys(), key=lambda k: -groups[k]["count"])
    top_stickers = []
    for i, k in enumerate(ranked_keys[:15], 1):
        g = groups[k]
        top_stickers.append({
            "rank": i,
            "veces": g["count"],
            "archivo": display_name(g),
            "archivos": sorted(g["names"]),
            "por_autor": {a: g["authors"].get(a, 0) for a in order if g["authors"].get(a)},
            "hash": None if k.startswith("file:") else k,
        })

    # top por autor agrupado por contenido
    top_by_author = {}
    for a in order:
        kc = Counter()
        for name, n in stk_author[a].items():
            k = hashes.get(name) or ("file:" + name)
            kc[k] += n
        top_by_author[a] = [{
            "veces": n,
            "archivo": display_name(groups[k]),
            "archivos": sorted(groups[k]["names"]),
            "hash": None if k.startswith("file:") else k,
        } for k, n in kc.most_common(5)]

    stats["stickers"] = {
        "enviados": sum(stk_counter.values()),
        "archivos_unicos": len(stk_counter),
        "distintos": len(groups),
        "con_archivo_en_carpeta": len(hashes),
        "top": top_stickers,
        "por_autor": {a: sum(stk_author[a].values()) for a in order},
        "top_por_autor": top_by_author,
    }

    # ---------------- mensajes notables
    longest = sorted(msgs, key=lambda m: len(m["clean"]), reverse=True)[:5]
    stats["mensajes_mas_largos"] = [{
        "fecha": m["dt"].isoformat(),
        "autor": m["author"],
        "caracteres": len(m["clean"]),
        "texto": m["clean"][:300],
    } for m in longest if m["clean"]]

    text_counter = Counter(m["clean"] for m in msgs if m["clean"] and not m["media"])
    stats["mensajes_repetidos"] = [[t, c] for t, c in text_counter.most_common(20)]
    single = Counter(m["clean"].strip().lower() for m in msgs
                     if m["clean"] and len(tokenize(m["clean"])) == 1)
    stats["palabras_sueltas"] = single.most_common(20)

    # ---------------- monólogos
    mono_best = {}
    last_author = None
    run = 0
    for m in msgs:
        if m["author"] == last_author:
            run += 1
        else:
            last_author = m["author"]
            run = 1
        if run > mono_best.get(m["author"], (0, None))[0]:
            mono_best[m["author"]] = (run, m["dt"])
    stats["monologo_max"] = {
        a: {"mensajes": v[0], "termina": v[1].isoformat()} for a, v in mono_best.items()
    }
    mono_txt = {}
    run = 0
    last_author = None
    for m in msgs:
        if m["omitted"] or m["deleted"] or not m["clean"]:
            # no reinicia, pero tampoco suma: se ignoran los mensajes sin texto
            continue
        if m["author"] == last_author:
            run += 1
        else:
            last_author = m["author"]
            run = 1
        if run > mono_txt.get(m["author"], (0, None))[0]:
            mono_txt[m["author"]] = (run, m["dt"])
    stats["monologo_texto_max"] = {
        a: {"mensajes": v[0], "termina": v[1].isoformat()} for a, v in mono_txt.items()
    }

    # ---------------- totales multimedia
    stats["totales"] = {
        "stickers": sum(len(m["sticker"]) for m in msgs),
        "imagenes": sum(len(m["image"]) for m in msgs),
        "videos": sum(len(m["video"]) for m in msgs),
        "audios": sum(len(m["audio"]) for m in msgs),
        "documentos": sum(len(m["doc"]) for m in msgs),
        "omitidos": sum(1 for m in msgs if m["omitted"]),
        "eliminados": sum(1 for m in msgs if m["deleted"]),
        "editados": sum(1 for m in msgs if m["edited"]),
        "solo_texto": sum(1 for m in msgs if not m["media"]),
    }

    # ---------------- menciones de llamadas
    calls = [m for m in msgs if re.search(r"\bllamada", m["clean"], re.I)]
    stats["menciones_llamada"] = len(calls)

    # sistema
    stats["sistema"] = [[t[:160], c] for t, c in Counter(t for _, t in system).most_common(10)]

    # ---------------- destacados auxiliares
    def top_author_of(field):
        vals = [(a, autores[a][field]) for a in order if autores[a][field]]
        vals.sort(key=lambda x: -x[1])
        return vals

    stats["destacados"] = {
        "top_palabras_global": stats["top_palabras_sin_stop"][:5],
        "top_emoji": stats["top_emojis"][0] if stats["top_emojis"] else None,
        "mas_stickers": top_author_of("stickers")[:3],
        "mas_audios": top_author_of("audios")[:3],
        "mas_imagenes": top_author_of("imagenes")[:3],
        "mas_emojis": top_author_of("emojis")[:3],
        "mas_eliminados": top_author_of("eliminados")[:3],
        "mas_editados": top_author_of("editados")[:3],
    }
    stats["top_palabras_global"] = stats["top_palabras_sin_stop"][:5]

    return stats


# --------------------------------------------------------------------------- #
#  Datos curiosos y preguntas (generados dinámicamente)
# --------------------------------------------------------------------------- #

def build_curiosities(stats) -> list:
    out = []
    msgs = stats["mensajes_totales"]
    authors = stats["orden_autores"]
    aut = stats["autores"]

    # 1. días
    d_act = stats["dias_activos"]
    d_cal = stats["dias_calendario"]
    s = f"Hay mensajes en **{fmt(d_act)} de {fmt(d_cal)} días** del período."
    if d_act == d_cal and d_cal > 1:
        s += " Es decir: **se escribieron todos y cada uno de los días, sin faltar ni uno**."
    if stats["racha_max_dias"] > 1:
        s += f" La racha más larga fue de **{fmt(stats['racha_max_dias'])} días seguidos**."
    out.append(s)

    # 2. ritmo
    if stats["dias_activos"]:
        avg = msgs / stats["dias_activos"]
        secs = 86400.0 / avg if avg else 0
        extra = ""
        if secs >= 60:
            m_, s_ = divmod(int(round(secs)), 60)
            h_, m_ = divmod(m_, 60)
            if h_:
                extra = f" (uno cada {h_} h {m_} min si se repartieran en 24 h)"
            else:
                extra = f" (uno cada {m_} min {s_} s si se repartieran en 24 h)"
        else:
            extra = f" (uno cada {int(round(secs))} s si se repartieran en 24 h)"
        out.append(f"**{fmt(msgs)} mensajes** en {fmt(d_cal)} días = **{fmt(round(avg))} mensajes por día activo**{extra}.")

    # 3. nocturnidad / hora pico
    horas = {int(k): v for k, v in stats["por_hora"].items()}
    if horas:
        h_top, n_top = max(horas.items(), key=lambda kv: kv[1])
        pn = stats["pct_nocturno_22_5"]
        if pn >= 30:
            out.append(f"**Casi la mitad de la relación pasa de noche:** el {dec(pn)} % de los mensajes se mandaron entre las 22:00 y las 04:59. La hora pico es las **{h_top:02d}:00** ({fmt(n_top)} mensajes).")
        else:
            out.append(f"La hora pico es las **{h_top:02d}:00** ({fmt(n_top)} mensajes). El {dec(pn)} % de los mensajes son entre las 22:00 y las 04:59.")

    # 4. día récord
    if stats["top_dias"]:
        d0, c0 = stats["top_dias"][0]
        y, mo, dd = d0.split("-")
        extra = ""
        if len(authors) >= 2:
            for a, lst in stats["top_dias_autor"].items():
                for d_, n_ in lst:
                    if d_ == d0:
                        extra += f" ({fmt(n_)} de {a})"
        out.append(f"**Día récord:** {dd}/{mo}/{y} con **{fmt(c0)} mensajes**{extra}.")
    if stats["por_mes"]:
        m_top, n_m = max(stats["por_mes"].items(), key=lambda kv: kv[1])
        out.append(f"**Mes récord:** {m_top} con {fmt(n_m)} mensajes.")

    # 5. stickers
    st = stats["stickers"]
    if st["top"]:
        top1 = st["top"][0]
        extra = ""
        if top1["por_autor"]:
            parts = [f"{a} {fmt(n)}" for a, n in sorted(top1["por_autor"].items(), key=lambda kv: -kv[1])]
            extra = " (" + ", ".join(parts) + ")"
        out.append(f"**El sticker más usado** fue `{top1['archivo']}`, enviado **{fmt(top1['veces'])} veces**{extra}. En total se mandaron {fmt(st['enviados'])} stickers ({fmt(st['distintos'])} distintos).")

    # 6. te amo
    ta = stats["te_amo_variantes"]
    if ta["total"]:
        parts = [f"{a} {fmt(n)}" for a, n in sorted(ta["por_autor"].items(), key=lambda kv: -kv[1])]
        s = f"Se dijeron **'te amo'** (con variantes tipo 'te amooo' o 't amo') **{fmt(ta['total'])} veces**: " + ", ".join(parts) + "."
        if stats["primer_te_amo"]:
            p = stats["primer_te_amo"]
            f_ = p["fecha"][:10]
            y, mo, dd = f_.split("-")
            s += f" El primero fue de **{p['autor']}** el {dd}/{mo}/{y}: _\"{p['texto'][:80]}\"_."
        out.append(s)

    # 7. palabra reina
    tp = stats["top_palabras_global"]
    if tp:
        w, n = tp[0]
        parts = []
        for a in authors:
            lst = stats["top_palabras_autor_sin_stop"].get(a, [])
            parts.append(f"{a}: " + ", ".join(f"'{x}' ({fmt(c)})" for x, c in lst[:3]))
        out.append(f"**La palabra más usada (sin contar muletillas)** es **'{w}'** ({fmt(n)} veces). Top por persona → " + " · ".join(parts) + ".")

    # 8. multimedia por persona
    d = stats["destacados"]
    if len(authors) >= 2:
        bits = []
        for key, label in (("mas_stickers", "stickers"), ("mas_imagenes", "fotos"),
                           ("mas_audios", "audios"), ("mas_emojis", "emojis")):
            arr = d.get(key) or []
            if len(arr) >= 2 and arr[0][1] > arr[1][1] > 0:
                ratio = arr[0][1] / arr[1][1]
                if ratio >= 1.5:
                    bits.append(f"{arr[0][0]} manda {dec(ratio)} veces más {label} ({fmt(arr[0][1])} vs {fmt(arr[1][1])})")
        if bits:
            out.append("**Balance multimedia:** " + "; ".join(bits) + ".")

    # 9. emojis
    if stats["top_emojis"]:
        top_em = stats["top_emojis"][:5]
        s = "**Emojis más usados en total:** " + " ".join(f"{e} {fmt(n)}" for e, n in top_em)
        parts = []
        for a in authors[:2]:
            lst = stats["top_emojis_autor"].get(a) or []
            if lst:
                parts.append(f"{a} es {lst[0][0]} ({fmt(lst[0][1])})")
        if parts:
            s += ". El favorito de cada uno: " + ", ".join(parts)
        out.append(s + ".")

    # 10. mensaje más largo
    if stats["mensajes_mas_largos"]:
        m = stats["mensajes_mas_largos"][0]
        y, mo, dd = m["fecha"][:10].split("-")
        snippet = m["texto"][:90].replace("\n", " ")
        out.append(f"**El mensaje más largo** es de **{m['autor']}**, {fmt(m['caracteres'])} caracteres el {dd}/{mo}/{y}: _\"{snippet}…\"_.")

    # 11. sesión más larga
    sm = stats["sesion_max"]
    y1 = sm["inicio"][:10].split("-")
    out.append(f"**La sesión más larga** duró **{human_duration(sm['minutos'] * 60)}** ({fmt(sm['minutos'])} min) a partir del {y1[2]}/{y1[1]}/{y1[0]}, con **{fmt(sm['mensajes'])} mensajes**.")

    # 12. silencio más largo
    if stats["top_silencios"]:
        g = stats["top_silencios"][0]
        y1 = g["desde"][:10].split("-")
        y2 = g["hasta"][:10].split("-")
        out.append(f"**El silencio más largo** duró **{dec(g['horas'])} horas** ({y1[2]}/{y1[1]}/{y1[0]} → {y2[2]}/{y2[1]}/{y2[0]}).")

    # 13. abre / cierra el día
    if len(authors) >= 2:
        fd = stats["primer_mensaje_del_dia"]
        ld = stats["ultimo_mensaje_del_dia"]
        f_top = max(fd.items(), key=lambda kv: kv[1]) if fd else None
        l_top = max(ld.items(), key=lambda kv: kv[1]) if ld else None
        if f_top and l_top:
            out.append(f"**{f_top[0]} abre el día más veces** ({fmt(f_top[1])} días) y **{l_top[0]} lo cierra más** ({fmt(l_top[1])} días).")

    # 14. velocidad de respuesta
    rt = stats["tiempo_respuesta"]
    fast = [(a, d["pct_1min"]) for a, d in rt.items() if d["respuestas"] > 10]
    if fast:
        fast.sort(key=lambda x: -x[1])
        best = fast[0]
        out.append(f"**Se contestan rapidísimo:** {best[0]} responde en menos de 1 minuto el {dec(best[1])} % de las veces.")

    # 15. risas
    r = stats["risas"]
    if r["mensajes_con_risa"]:
        p = 100 * r["mensajes_con_risa"] / msgs
        out.append(f"**{fmt(r['mensajes_con_risa'])} mensajes tienen risa** ({dec(p)} % del total). Formas más usadas: " + ", ".join(f"'{x}'" for x, _ in r["top_formas"][:5]) + ".")

    # 16. eliminados / editados
    t = stats["totales"]
    if t["eliminados"] or t["editados"]:
        s = f"**{fmt(t['eliminados'])} mensajes eliminados** y **{fmt(t['editados'])} editados**."
        el = d.get("mas_eliminados") or []
        ed = d.get("mas_editados") or []
        if el:
            s += " Eliminados: " + ", ".join(f"{a} {fmt(n)}" for a, n in el) + "."
        if len(ed) >= 1:
            s += " Editados: " + ", ".join(f"{a} {fmt(n)}" for a, n in ed) + "."
        out.append(s)

    # 17. omitidos
    if t["omitidos"]:
        # día con más omitidos: no está en stats, se aproxima mencionando total
        out.append(f"**{fmt(t['omitidos'])} archivos quedaron como multimedia omitida** en el export y no se pueden clasificar.")

    # 18. saludos
    fr = stats["frases"]
    if msgs > 1000:
        hola = fr.get("hola", {}).get("total", 0)
        buenas = fr.get("buenas noches", {}).get("total", 0)
        if hola + buenas < msgs * 0.002:
            out.append(f"Pese a los {fmt(msgs)} mensajes, **'hola' se dijo solo {fmt(hola)} veces** y **'buenas noches' {fmt(buenas)}**: se hablan todo el día.")

    # 19. primer / último mensaje
    if stats.get("primer_mensaje_texto"):
        p = stats["primer_mensaje_texto"]
        u = stats["ultimo_mensaje_texto"]
        out.append(f"**Primer mensaje:** {p['autor']}: _\"{p['texto'][:60]}\"_. **Último:** {u['autor']}: _\"{u['texto'][:60]}\"_.")
    return out


def build_questions(stats) -> list:
    """Devuelve hasta 10 preguntas (q, respuesta) para jugar con el chat."""
    qs = []
    authors = stats["orden_autores"]
    aut = stats["autores"]
    A = authors[0] if authors else "una persona"
    B = authors[1] if len(authors) > 1 else None
    msgs = stats["mensajes_totales"]
    ta = stats["te_amo_variantes"]
    fr = stats["frases"]

    # 1 sticker
    st = stats["stickers"]
    if st["top"]:
        t1 = st["top"][0]
        extra = ""
        if t1["por_autor"]:
            extra = " (" + ", ".join(f"{a} {fmt(n)}" for a, n in sorted(t1["por_autor"].items(), key=lambda kv: -kv[1])) + ")"
        q = "¿Cuál fue el sticker más usado de toda la conversación?"
        a = f"`{t1['archivo']}`, enviado {fmt(t1['veces'])} veces{extra}."
        if B:
            for who in reversed(authors):
                lst = st["top_por_autor"].get(who) or []
                if lst:
                    a += f" El favorito de {who} es `{lst[0]['archivo']}` ({fmt(lst[0]['veces'])} veces)."
                    break
        qs.append((q, a))

    # 2 te amo
    if ta["total"] and stats["primer_te_amo"]:
        p = stats["primer_te_amo"]
        y, mo, dd = p["fecha"][:10].split("-")
        parts = ", ".join(f"{a} {fmt(n)}" for a, n in sorted(ta["por_autor"].items(), key=lambda kv: -kv[1]))
        qs.append((
            "¿Quién dijo \"te amo\" primero y cuándo?",
            f"{p['autor']}, el {dd}/{mo}/{y} a las {p['fecha'][11:16]}: _\"{p['texto'][:90]}\"_. En total se dijeron {fmt(ta['total'])} 'te amo' con variantes ({parts}). ¿Te acordás qué había pasado justo antes?"
        ))
    elif stats["top_palabras_global"]:
        w, n = stats["top_palabras_global"][0]
        qs.append(("¿Cuál es la palabra más usada de la conversación?",
                   f"'{w}', {fmt(n)} veces."))

    # 3 quién manda más
    if B:
        qs.append((
            f"Sin mirar: ¿quién mandó más mensajes, {A} o {B}?",
            f"{A}: {fmt(aut[A]['mensajes'])} ({dec(aut[A]['porcentaje'])} %) vs {B}: {fmt(aut[B]['mensajes'])} ({dec(aut[B]['porcentaje'])} %)."
        ))

    # 4 palabra más usada / amor
    if "amor" in fr:
        fa = fr["amor"]
        parts = ", ".join(f"{a} {fmt(n)}" for a, n in sorted(fa["por_autor"].items(), key=lambda kv: -kv[1]))
        qs.append((
            "¿Cuántas veces creés que se dijeron \"amor\" entre los dos?",
            f"{fmt(fa['total'])} veces ({parts})."
        ))
    elif stats["top_palabras_global"]:
        w, n = stats["top_palabras_global"][0]
        qs.append((f"¿Cuántas veces se dijo \"{w}\" en el chat?", f"{fmt(n)} veces."))

    # 5 día récord
    if stats["top_dias"]:
        d0, c0 = stats["top_dias"][0]
        y, mo, dd = d0.split("-")
        extra = ""
        if B:
            bits = []
            for a in authors:
                for d_, n_ in stats["top_dias_autor"].get(a, []):
                    if d_ == d0:
                        bits.append(f"{fmt(n_)} de {a}")
            if bits:
                extra = " (" + ", ".join(bits) + ")"
        qs.append((f"¿Cuál fue el día con más mensajes y te acordás qué pasó?",
                   f"El {dd}/{mo}/{y}: {fmt(c0)} mensajes{extra}."))

    # 6 hora pico / nocturnidad
    horas = {int(k): v for k, v in stats["por_hora"].items()}
    if horas:
        h_top, n_top = max(horas.items(), key=lambda kv: kv[1])
        qs.append((
            "¿A qué hora hablamos más y qué porcentaje de nuestros mensajes es de madrugada?",
            f"La hora pico es las {h_top:02d}:00 ({fmt(n_top)} mensajes). El {dec(stats['pct_nocturno_22_5'])} % se mandó entre las 22 y las 5."
        ))

    # 7 racha
    qs.append((
        "¿Cuántos días seguidos hablamos sin faltar ni uno?",
        f"{fmt(stats['racha_max_dias'])} días ({stats['racha_max_rango'][0]} → {stats['racha_max_rango'][1]}). En total hay mensajes en {fmt(stats['dias_activos'])} de {fmt(stats['dias_calendario'])} días."
    ))

    # 8 sesión / silencio
    sm = stats["sesion_max"]
    y1, m1, d1 = sm["inicio"][:10].split("-")
    extra = ""
    if stats["top_silencios"]:
        g = stats["top_silencios"][0]
        extra = f" El silencio más largo fue de {dec(g['horas'])} horas ({g['desde'][:10]} → {g['hasta'][:10]})."
    qs.append((
        "¿Cuánto duró nuestra charla más larga de corrido y cuál fue el silencio más largo?",
        f"La charla más larga duró {human_duration(sm['minutos'] * 60)} ({fmt(sm['minutos'])} min) desde el {d1}/{m1}/{y1}, con {fmt(sm['mensajes'])} mensajes.{extra}"
    ))

    # 9 mensaje más largo
    if stats["mensajes_mas_largos"]:
        ml = stats["mensajes_mas_largos"][0]
        y, mo, dd = ml["fecha"][:10].split("-")
        qs.append((
            "¿Cuál fue el mensaje más largo que nos mandamos y de qué era?",
            f"Uno de {ml['autor']} de {fmt(ml['caracteres'])} caracteres el {dd}/{mo}/{y}: _\"{ml['texto'][:110].replace(chr(10),' ')}…\"_"
        ))

    # 10 emojis
    if stats["top_emojis"]:
        parts = []
        for a in authors[:2]:
            lst = stats["top_emojis_autor"].get(a) or []
            if lst:
                parts.append(f"{a} usa {lst[0][0]} ({fmt(lst[0][1])} veces)")
        q = "¿Qué emoji uso más cada uno?"
        a_ = "; ".join(parts) + "." if parts else "No se detectaron emojis."
        ld = stats["ultimo_mensaje_del_dia"]
        if len(authors) >= 2 and ld:
            top_l = max(ld.items(), key=lambda kv: kv[1])
            a_ += f" Bonus: {top_l[0]} cierra más días con el último mensaje ({fmt(top_l[1])} vs {fmt(sum(ld.values()) - top_l[1])})."
        qs.append((q, a_))

    # completar con extras si faltan (chats raros / sin stickers / etc.)
    extras = []
    if stats["frases"].get("buenas noches") or msgs > 500:
        extras.append(("¿Cuántos mensajes con risa hay en el chat?",
                       f"{fmt(stats['risas']['mensajes_con_risa'])} mensajes ({dec(100 * stats['risas']['mensajes_con_risa'] / msgs)} % del total)."))
    if stats["mensajes_repetidos"]:
        t0, c0 = stats["mensajes_repetidos"][0]
        extras.append(("¿Cuál es el mensaje exacto más repetido?",
                       f"\"{t0}\" ({fmt(c0)} veces)."))
    if stats["frases"].get("perdón"):
        pf = stats["frases"].get("perdón", {}).get("por_autor", {})
        extras.append(("¿Cuántas veces pidió perdón cada uno?",
                       ", ".join(f"{a}: {fmt(n)}" for a, n in pf.items()) + "."))
    if stats["totales"]["stickers"] or stats["totales"]["imagenes"]:
        t = stats["totales"]
        extras.append(("¿Cuántos stickers, fotos, videos y audios hay en total?",
                       f"{fmt(t['stickers'])} stickers, {fmt(t['imagenes'])} fotos, {fmt(t['videos'])} videos y {fmt(t['audios'])} audios."))
    extras.append(("¿Cuántos mensajes hay en total y cuántos por día?",
                   f"{fmt(msgs)} mensajes; {fmt(round(stats['prom_mensajes_por_dia_activo']))} por día activo en promedio."))
    for q, a_ in extras:
        if len(qs) >= 10:
            break
        qs.append((q, a_))
    return qs[:10]


# --------------------------------------------------------------------------- #
#  Exportar stickers a PNG
# --------------------------------------------------------------------------- #

def convert_to_png(src: str, dst: Path):
    try:
        if dst.exists() and dst.stat().st_size > 0:
            return True
        ff = shutil.which("ffmpeg")
        if ff:
            r = subprocess.run(
                [ff, "-loglevel", "error", "-y", "-i", src, "-frames:v", "1",
                 str(dst)],
                capture_output=True
            )
            if dst.exists() and dst.stat().st_size > 0:
                return True
        for tool, args in (("magick", [src + "[0]", str(dst)]),
                           ("convert", [src + "[0]", str(dst)]),
                           ("magick", [src, str(dst)]),
                           ("convert", [src, str(dst)])):
            exe = shutil.which(tool)
            if not exe:
                continue
            subprocess.run([exe] + args, capture_output=True)
            if dst.exists() and dst.stat().st_size > 0:
                return True
    except Exception:
        pass
    return False


def export_top_stickers(stats, media_dir: Path, out_dir: Path, limit: int = 6):
    exported = []
    st = stats["stickers"]
    if not st.get("top"):
        return exported
    media_idx = index_media(media_dir)
    outdir = out_dir / "stickers_top"
    wanted = []
    for t in st["top"]:
        wanted.append(t["archivo"])
        if len(wanted) >= limit:
            break
    if not wanted:
        return exported
    outdir.mkdir(parents=True, exist_ok=True)
    seen = set()
    for i, name in enumerate(wanted, 1):
        if name in seen:
            continue
        seen.add(name)
        src = media_idx.get(os.path.basename(name))
        if not src:
            continue
        safe = safe_filename(os.path.splitext(os.path.basename(name))[0], 60)
        dst = outdir / f"{i:02d}_{safe}.png"
        if convert_to_png(src, dst):
            exported.append(str(dst.relative_to(out_dir)))
    return exported


# --------------------------------------------------------------------------- #
#  Reportes
# --------------------------------------------------------------------------- #

DIAS = ["lunes", "martes", "miércoles", "jueves", "viernes", "sábado", "domingo"]


def sticker_by_parts(t):
    if not t.get("por_autor"):
        return "—"
    return ", ".join(f"{a} {fmt(n)}" for a, n in
                     sorted(t["por_autor"].items(), key=lambda kv: -kv[1]))


def build_informe(stats) -> str:
    L = []
    w = L.append
    authors = stats["orden_autores"]
    aut = stats["autores"]
    meta = stats["meta"]
    first = stats["primer_mensaje"]
    last = stats["ultimo_mensaje"]
    y1, m1, d1 = first[:10].split("-")
    y2, m2, d2 = last[:10].split("-")

    w("# Informe del chat")
    w("")
    w(f"- **Archivo:** `{meta.get('archivo', '')}`")
    w(f"- **Mensajes analizados:** **{fmt(stats['mensajes_totales'])}**")
    nd = stats['dias_calendario']
    w(f"- **Período:** {d1}/{m1}/{y1} {first[11:16]} → {d2}/{m2}/{y2} {last[11:16]} ({fmt(nd)} {'día' if nd == 1 else 'días'})")
    w(f"- **Días con actividad:** {fmt(stats['dias_activos'])} de {fmt(stats['dias_calendario'])}")
    w(f"- **Mensajes por día activo (promedio):** {fmt(round(stats['prom_mensajes_por_dia_activo']))}")
    w("")

    # --- resumen por persona
    w("## 1. Mensajes por persona")
    w("")
    hdr = "| | " + " | ".join(md_cell(a) for a in authors) + " |"
    w(hdr)
    w("|---|" + "---|" * len(authors))

    def row(label, fn):
        w(f"| {label} | " + " | ".join(fn(a) for a in authors) + " |")

    row("Mensajes", lambda a: f"**{fmt(aut[a]['mensajes'])}** ({dec(aut[a]['porcentaje'])} %)")
    row("Palabras", lambda a: fmt(aut[a]["palabras"]))
    row("Caracteres", lambda a: fmt(aut[a]["caracteres"]))
    row("Prom. palabras/mensaje", lambda a: dec(aut[a]["prom_palabras"], 2))
    row("Preguntas (?)", lambda a: fmt(aut[a]["preguntas"]))
    row("Mensajes en mayúsculas", lambda a: fmt(aut[a]["mayusculas"]))
    row("Solo emojis", lambda a: fmt(aut[a]["solo_emoji"]))
    row("Stickers", lambda a: fmt(aut[a]["stickers"]))
    row("Fotos", lambda a: fmt(aut[a]["imagenes"]))
    row("Videos", lambda a: fmt(aut[a]["videos"]))
    row("Audios", lambda a: fmt(aut[a]["audios"]))
    row("Documentos", lambda a: fmt(aut[a]["documentos"]))
    row("Emojis", lambda a: fmt(aut[a]["emojis"]))
    row("Mensajes con risa", lambda a: fmt(aut[a]["risas"]))
    row("Editados", lambda a: fmt(aut[a]["editados"]))
    row("Eliminados", lambda a: fmt(aut[a]["eliminados"]))
    row("Multimedia omitida", lambda a: fmt(aut[a]["omitidos"]))
    w("")

    # --- totales
    t = stats["totales"]
    w("### Totales")
    w("")
    w(f"- Mensajes: **{fmt(stats['mensajes_totales'])}** · palabras: {fmt(stats['palabras_totales'])} · palabras distintas: {fmt(stats['palabras_unicas'])}")
    w(f"- Stickers: {fmt(t['stickers'])} · fotos: {fmt(t['imagenes'])} · videos: {fmt(t['videos'])} · audios: {fmt(t['audios'])} · documentos: {fmt(t['documentos'])}")
    w(f"- Multimedia omitida: {fmt(t['omitidos'])} · mensajes eliminados: {fmt(t['eliminados'])} · editados: {fmt(t['editados'])}")
    w(f"- Mensajes solo de texto: {fmt(t['solo_texto'])} ({pct(t['solo_texto'], stats['mensajes_totales'])} %)")
    w("")

    # --- años / meses
    w("## 2. Actividad por año y mes")
    w("")
    w("| Año | Mensajes | " + " | ".join(md_cell(a) for a in authors) + " |")
    w("|---|---|" + "---|" * len(authors))
    for y, c in stats["por_anio"].items():
        parts = []
        ya = stats["por_anio_autor"].get(y, {})
        for a in authors:
            parts.append(fmt(ya.get(a, 0)))
        w(f"| {y} | {fmt(c)} | " + " | ".join(parts) + " |")
    w("")
    w("**Top 5 meses:** " + " · ".join(f"{k}: {fmt(v)}" for k, v in sorted(stats["por_mes"].items(), key=lambda kv: -kv[1])[:5]))
    w("")
    w("**Top 5 días:** " + " · ".join(f"{d} ({fmt(c)})" for d, c in stats["top_dias"][:5]))
    w("")

    # --- frases
    w("## 3. Frases y cariño")
    w("")
    if stats["frases"]:
        w("| Frase | Total | " + " | ".join(md_cell(a) for a in authors) + " |")
        w("|---|---|" + "---|" * len(authors))
        for name, d in stats["frases"].items():
            parts = [fmt(d["por_autor"].get(a, 0)) for a in authors]
            w(f"| {md_cell(name)} | **{fmt(d['total'])}** | " + " | ".join(parts) + " |")
        w("")
    ta = stats["te_amo_variantes"]
    if ta["total"]:
        parts = ", ".join(f"{a}: {fmt(n)}" for a, n in sorted(ta["por_autor"].items(), key=lambda kv: -kv[1]))
        w(f"- **'Te amo' en cualquier variante** (te amo / te amooo / t amo / teamo): **{fmt(ta['total'])}** → {parts}")
    if stats["primer_te_amo"]:
        p = stats["primer_te_amo"]
        y, mo, dd = p["fecha"][:10].split("-")
        w(f"- **Primer 'te amo':** {p['autor']}, {dd}/{mo}/{y} {p['fecha'][11:16]} → _\"{p['texto']}\"_")
    w("")

    # --- palabras
    w("## 4. Palabras más usadas")
    w("")
    if stats["top_palabras_global"]:
        w("**Global (sin muletillas):** " + ", ".join(f"{x} ({fmt(n)})" for x, n in stats["top_palabras_global"]))
        w("")
    for a in authors:
        lst = stats["top_palabras_autor_sin_stop"].get(a, [])[:10]
        w(f"- **{a}**: " + ", ".join(f"{x} ({fmt(n)})" for x, n in lst))
    w("")
    w("**Muletillas más usadas (contando todo):**")
    for a in authors:
        raw = stats["top_palabras_autor"].get(a, [])[:5]
        w(f"- {a}: " + ", ".join(f"'{x}' ({fmt(n)})" for x, n in raw))
    w("")
    if stats["mensajes_repetidos"]:
        w("**Mensajes exactos más repetidos:** " + " · ".join(f"\"{md_cell(x, 30)}\" x{fmt(c)}" for x, c in stats["mensajes_repetidos"][:10]))
        w("")
    w(f"**Risas:** {fmt(stats['risas']['mensajes_con_risa'])} mensajes con risa " +
      "(" + ", ".join(f"{a} {fmt(stats['risas']['por_autor'].get(a, 0))}" for a in authors) + "). " +
      "Formas: " + ", ".join(f"'{x}'" for x, _ in stats["risas"]["top_formas"][:6]))
    w("")

    # --- stickers
    w("## 5. Stickers")
    w("")
    st = stats["stickers"]
    w(f"- Enviados: **{fmt(st['enviados'])}** · distintos: **{fmt(st['distintos'])}** · archivos únicos referenciados: {fmt(st['archivos_unicos'])}")
    w("- Por persona: " + " · ".join(f"{a}: {fmt(n)}" for a, n in st["por_autor"].items()))
    w("")
    if st["top"]:
        w("### Top stickers")
        w("")
        w("| # | Veces | Archivo | Quién |")
        w("|---|---|---|---|")
        for s_ in st["top"][:10]:
            w(f"| {s_['rank']} | **{fmt(s_['veces'])}** | `{md_cell(s_['archivo'])}` | {sticker_by_parts(s_)} |")
        w("")
        w("**Top 5 de cada uno:**")
        for a in authors:
            lst = st["top_por_autor"].get(a, [])
            if lst:
                w(f"- **{a}**: " + ", ".join(f"`{x['archivo']}` ({fmt(x['veces'])})" for x in lst))
        w("")

    # --- emojis
    w("## 6. Emojis")
    w("")
    if stats["top_emojis"]:
        w("**Global:** " + " ".join(f"{e} ({fmt(n)})" for e, n in stats["top_emojis"][:15]))
        w("")
        for a in authors:
            lst = stats["top_emojis_autor"].get(a, [])[:8]
            w(f"- **{a}**: " + " ".join(f"{e} ({fmt(n)})" for e, n in lst))
        w("")
    else:
        w("No se detectaron emojis.")
        w("")

    # --- tiempos
    w("## 7. Tiempos, sesiones y hábitos")
    w("")
    w("**Por hora del día:** " + " · ".join(f"{h:02d}h: {fmt(n)}" for h, n in sorted(((int(k), v) for k, v in stats["por_hora"].items()), key=lambda kv: -kv[1])[:6]))
    w("")
    w("**Por día de la semana:** " + " · ".join(f"{DIAS[int(k)]}: {fmt(v)}" for k, v in sorted(stats["por_dia_semana"].items(), key=lambda kv: -kv[1])))
    w("")
    w("**Hora pico de cada uno:** " + " · ".join(
        f"{a}: " + ", ".join(f"{h:02d}h ({fmt(n)})" for h, n in stats["top_horas_autor"].get(a, [])[:3])
        for a in authors))
    w("")
    w(f"- **Mensajes entre las 22:00 y las 04:59:** {dec(stats['pct_nocturno_22_5'])} %")
    w(f"- **Racha más larga:** {fmt(stats['racha_max_dias'])} días ({stats['racha_max_rango'][0]} → {stats['racha_max_rango'][1]}) · racha final: {stats['racha_actual']} días")
    w(f"- **Sesiones** (corte de {dec(meta.get('session_gap_min', 60), 0)} min): {fmt(stats['sesiones'])} · duración promedio: {dec(stats['sesion_prom_min'])} min")
    sm = stats["sesion_max"]
    y1_, m1_, d1_ = sm["inicio"][:10].split("-")
    w(f"- **Sesión más larga:** {human_duration(sm['minutos'] * 60)} ({fmt(sm['minutos'])} min), {fmt(sm['mensajes'])} mensajes · inicio {d1_}/{m1_}/{y1_} {sm['inicio'][11:16]} → fin {sm['fin'][:10]} {sm['fin'][11:16]}")
    if stats["top_silencios"]:
        w("- **Silencios más largos:** " + " · ".join(f"{dec(g['horas'])} h ({g['desde'][:16].replace('T',' ')} → {g['hasta'][:16].replace('T',' ')})" for g in stats["top_silencios"][:3]))
    w("")
    w("**Tiempo de respuesta (cuando contesta el otro):**")
    w("")
    w("| | Respuestas | Mediana | Promedio | < 30 s | < 1 min | < 5 min |")
    w("|---|---|---|---|---|---|---|")
    for a in authors:
        d = stats["tiempo_respuesta"].get(a, {})
        w(f"| {md_cell(a)} | {fmt(d.get('respuestas', 0))} | {human_duration(d.get('mediana_s', 0))} | {human_duration(d.get('promedio_s', 0))} | {dec(d.get('pct_30s', 0))} % | {dec(d.get('pct_1min', 0))} % | {dec(d.get('pct_5min', 0))} % |")
    w("")
    if len(authors) >= 2:
        w("- **Primer mensaje del día:** " + " · ".join(f"{a}: {fmt(n)} días" for a, n in sorted(stats["primer_mensaje_del_dia"].items(), key=lambda kv: -kv[1])))
        w("- **Último mensaje del día:** " + " · ".join(f"{a}: {fmt(n)} días" for a, n in sorted(stats["ultimo_mensaje_del_dia"].items(), key=lambda kv: -kv[1])))
        w("")
    w("**Monólogos (mensajes seguidos sin que conteste el otro):**")
    for a in authors:
        m_all = stats["monologo_max"].get(a)
        m_txt = stats["monologo_texto_max"].get(a)
        bits = []
        if m_all:
            bits.append(f"{fmt(m_all['mensajes'])} seguidos en total (hasta {m_all['termina'][:16].replace('T', ' ')})")
        if m_txt:
            bits.append(f"{fmt(m_txt['mensajes'])} seguidos solo de texto")
        if bits:
            w(f"- **{a}**: " + "; ".join(bits))
    w("")
    w(f"- Menciones de la palabra 'llamada': {fmt(stats['menciones_llamada'])} (el export no trae registro de llamadas)")
    w("")

    # --- mensajes más largos
    if stats["mensajes_mas_largos"]:
        w("## 8. Mensajes más largos")
        w("")
        for m in stats["mensajes_mas_largos"]:
            y, mo, dd = m["fecha"][:10].split("-")
            w(f"- {dd}/{mo}/{y} · **{m['autor']}** · {fmt(m['caracteres'])} car.: _\"{md_cell(m['texto'], 240)}\"_")
        w("")

    # --- curiosidades
    w("## 9. Datos curiosos")
    w("")
    for i, c in enumerate(build_curiosities(stats), 1):
        w(f"{i}. {c}")
    w("")

    # --- preguntas
    w("## 10. Preguntas para jugar")
    w("")
    for i, (q, a_) in enumerate(build_questions(stats), 1):
        w(f"**{i}. {q}**")
        w(f"> {a_}")
        w("")

    # --- metodología
    w("## Metodología")
    w("")
    w(f"- Generado con **{APP_NAME}** v{VERSION}.")
    w("- Se excluyeron los mensajes de sistema (cifrado, contacto, mensajes fijados, etc.).")
    w("- Las palabras se normalizaron (minúsculas y sin tildes; se conserva la ñ) y se filtraron muletillas para el ranking principal.")
    w("- El conteo de stickers se hace por nombre de archivo repetido en el export; si los archivos están presentes se agrupan por hash de contenido (MD5).")
    w("- 'Te amo' con variantes incluye formas como 'te amooo', 't amo' y 'teamo'.")
    w("- Los archivos 'multimedia omitida' no se pueden clasificar por tipo.")
    w("- El export de WhatsApp no incluye registros de llamadas.")
    w("- Fecha de análisis: " + datetime.now().strftime("%d/%m/%Y %H:%M"))
    w("")
    return "\n".join(L)


def build_reporte_extendido(stats) -> str:
    L = []
    w = L.append
    authors = stats["orden_autores"]
    w("# Reporte extendido — tablas completas")
    w("")
    w("## Por año y autor")
    w("")
    w("| Año | " + " | ".join(md_cell(a) for a in authors) + " | Total |")
    w("|---|" + "---|" * (len(authors) + 1))
    for y, c in stats["por_anio"].items():
        ya = stats["por_anio_autor"].get(y, {})
        w(f"| {y} | " + " | ".join(fmt(ya.get(a, 0)) for a in authors) + f" | {fmt(c)} |")
    w("")
    w("## Por mes")
    w("")
    w("| Mes | Mensajes |")
    w("|---|---|")
    for k, v in stats["por_mes"].items():
        w(f"| {k} | {fmt(v)} |")
    w("")
    w("## Por hora del día")
    w("")
    w("| Hora | Mensajes |")
    w("|---|---|")
    for h in range(24):
        w(f"| {h:02d}:00 | {fmt(stats['por_hora'].get(str(h), 0))} |")
    w("")
    w("## Por día de la semana")
    w("")
    w("| Día | Mensajes |")
    w("|---|---|")
    for d in range(7):
        w(f"| {DIAS[d]} | {fmt(stats['por_dia_semana'].get(str(d), 0))} |")
    w("")
    w("## Top 10 días")
    w("")
    for d, c in stats["top_dias"]:
        w(f"- {d}: {fmt(c)}")
    w("")
    w("## Top días por autor")
    w("")
    for a in authors:
        w(f"- **{a}**: " + " · ".join(f"{d} ({fmt(c)})" for d, c in stats["top_dias_autor"].get(a, [])))
    w("")
    w("## Top horas por autor")
    w("")
    for a in authors:
        w(f"- **{a}**: " + " · ".join(f"{h:02d}:00 ({fmt(c)})" for h, c in stats["top_horas_autor"].get(a, [])))
    w("")
    w("## Rachas más largas")
    w("")
    for n, d1, d2 in stats["top_rachas"]:
        w(f"- {fmt(n)} días: {d1} → {d2}")
    w("")
    w("## Palabras (top 30 global con y sin muletillas)")
    w("")
    w("**Con muletillas:** " + ", ".join(f"{x} ({fmt(n)})" for x, n in stats["top_palabras_raw"][:30]))
    w("")
    w("**Sin muletillas:** " + ", ".join(f"{x} ({fmt(n)})" for x, n in stats["top_palabras_sin_stop"][:30]))
    w("")
    w("## Top palabras por autor (con muletillas)")
    w("")
    for a in authors:
        w(f"- **{a}**: " + ", ".join(f"{x} ({fmt(n)})" for x, n in stats["top_palabras_autor"].get(a, [])))
    w("")
    w("## Bigramas más usados (sin muletillas)")
    w("")
    for b_, n in stats["top_bigramas"]:
        w(f"- \"{b_}\": {fmt(n)}")
    w("")
    w("## Palabras sueltas más frecuentes (mensajes de una sola palabra)")
    w("")
    w(", ".join(f"\"{x}\" x{fmt(c)}" for x, c in stats["palabras_sueltas"][:20]))
    w("")
    w("## Emojis (top 25)")
    w("")
    w(" ".join(f"{e} ({fmt(n)})" for e, n in stats["top_emojis"]))
    w("")
    w("## Mensajes repetidos")
    w("")
    for t_, c in stats["mensajes_repetidos"]:
        w(f"- \"{md_cell(t_, 80)}\" x{fmt(c)}")
    w("")
    w("## Mensajes de sistema")
    w("")
    for t_, c in stats.get("sistema", [])[:10]:
        w(f"- x{fmt(c)}: {md_cell(t_, 160)}")
    w("")
    return "\n".join(L)


# --------------------------------------------------------------------------- #
#  Informe HTML (autocontenido, interactivo)
# --------------------------------------------------------------------------- #

def _h(s) -> str:
    return html_lib.escape(str(s), quote=True)


def _md_inline(s: str) -> str:
    """Convierte **negrita**, _cursiva_ y `código` a HTML (texto ya escapado)."""
    s = _h(s)
    codes = []

    def keep_code(m):
        codes.append(m.group(1))
        return f"\x00{len(codes) - 1}\x00"

    s = re.sub(r"`([^`]+)`", keep_code, s)
    s = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", s)
    s = re.sub(r"_(.+?)_", r"<em>\1</em>", s)
    s = re.sub(r"\x00(\d+)\x00", lambda m: f"<code>{codes[int(m.group(1))]}</code>", s)
    return s


def _html_table(headers, rows, cls="") -> str:
    out = [f'<div class="tw"><table class="{cls}"><thead><tr>']
    out += [f"<th>{_h(x)}</th>" for x in headers]
    out.append("</tr></thead><tbody>")
    for row in rows:
        out.append("<tr>" + "".join(f"<td>{c}</td>" for c in row) + "</tr>")
    out.append("</tbody></table></div>")
    return "".join(out)


def build_html(stats, out_dir: Path, exported) -> str:
    authors = stats["orden_autores"]
    aut = stats["autores"]
    meta = stats.get("meta", {})
    first = stats["primer_mensaje"]
    last = stats["ultimo_mensaje"]
    y1, m1, d1 = first[:10].split("-")
    y2, m2, d2 = last[:10].split("-")
    t = stats["totales"]
    ta = stats["te_amo_variantes"]
    st = stats["stickers"]

    def chips(items):
        return '<div class="chips">' + "".join(
            f'<div class="chip"><b>{v}</b><span>{k}</span></div>' for k, v in items
        ) + "</div>"

    # ---------- hero
    hero_chips = [
        ("Mensajes", fmt(stats["mensajes_totales"])),
        ("Días con actividad", f"{fmt(stats['dias_activos'])} / {fmt(stats['dias_calendario'])}"),
        ("Racha más larga", f"{fmt(stats['racha_max_dias'])} días"),
        ("Mensajes por día activo", fmt(round(stats["prom_mensajes_por_dia_activo"]))),
        ("Stickers enviados", fmt(st["enviados"])),
        ("'Te amo' (variantes)", fmt(ta["total"])),
    ]
    if stats["top_palabras_global"]:
        w0, n0 = stats["top_palabras_global"][0]
        hero_chips.append(("Palabra reina", f"{w0} · {fmt(n0)}"))

    # ---------- tarjetas por persona
    card_rows = [
        ("Palabras", lambda a: fmt(aut[a]["palabras"])),
        ("Caracteres", lambda a: fmt(aut[a]["caracteres"])),
        ("Prom. palabras/mensaje", lambda a: dec(aut[a]["prom_palabras"], 2)),
        ("Preguntas", lambda a: fmt(aut[a]["preguntas"])),
        ("Stickers", lambda a: fmt(aut[a]["stickers"])),
        ("Fotos", lambda a: fmt(aut[a]["imagenes"])),
        ("Videos", lambda a: fmt(aut[a]["videos"])),
        ("Audios", lambda a: fmt(aut[a]["audios"])),
        ("Documentos", lambda a: fmt(aut[a]["documentos"])),
        ("Emojis", lambda a: fmt(aut[a]["emojis"])),
        ("Mensajes con risa", lambda a: fmt(aut[a]["risas"])),
        ("Editados", lambda a: fmt(aut[a]["editados"])),
        ("Eliminados", lambda a: fmt(aut[a]["eliminados"])),
        ("Multimedia omitida", lambda a: fmt(aut[a]["omitidos"])),
    ]
    cards_html = []
    for a in authors:
        d = aut[a]
        rows = "".join(
            f"<div class='kv'><span>{_h(label)}</span><b>{fn(a)}</b></div>" for label, fn in card_rows
        )
        cards_html.append(f"""
        <article class="card person">
          <div class="person-head"><h3>{_h(a)}</h3><span class="pct">{dec(d['porcentaje'])} %</span></div>
          <div class="bignum">{fmt(d['mensajes'])}<small> mensajes</small></div>
          <div class="kv-grid">{rows}</div>
        </article>""")
    cards_html = '<div class="persons">' + "".join(cards_html) + "</div>"

    # ---------- curiosidades
    curios = "".join(f"<li>{_md_inline(c)}</li>" for c in build_curiosities(stats))

    # ---------- preguntas
    preguntas = "".join(
        f'<details class="qa"><summary><span>{i}.</span> {_md_inline(q)}</summary>'
        f'<div class="answer">{_md_inline(a_)}</div></details>'
        for i, (q, a_) in enumerate(build_questions(stats), 1)
    )

    # ---------- stickers top
    sticker_cards = []
    tops = st.get("top") or []
    for rel in exported or []:
        m = re.search(r"(\d+)_", os.path.basename(rel))
        if not m:
            continue
        idx = int(m.group(1)) - 1
        if not (0 <= idx < len(tops)):
            continue
        item = tops[idx]
        p = out_dir / rel
        if not p.exists():
            continue
        try:
            b64 = base64.b64encode(p.read_bytes()).decode("ascii")
        except Exception:
            continue
        who = " · ".join(f"{_h(k)} {fmt(v)}" for k, v in
                         sorted(item.get("por_autor", {}).items(), key=lambda kv: -kv[1]))
        sticker_cards.append(f"""
        <figure class="stk">
          <div class="stk-img"><img src="data:image/png;base64,{b64}" alt="Sticker {_h(item['archivo'])}"></div>
          <figcaption><b>#{idx + 1} · {fmt(item['veces'])} veces</b><code>{_h(item['archivo'])}</code><span>{who or '—'}</span></figcaption>
        </figure>""")
    stickers_section = ""
    if sticker_cards:
        stickers_section = f"""
        <section id="stickers">
          <h2>Stickers más usados</h2>
          <p class="lead">Los más enviados del chat, agrupados por contenido. Podés ver el resto en <code>stickers_top/</code>.</p>
          <div class="stk-grid">{''.join(sticker_cards)}</div>
        </section>"""

    # ---------- tabla comparativa
    comp_rows = [
        ("Mensajes", lambda a: f"<strong>{fmt(aut[a]['mensajes'])}</strong> ({dec(aut[a]['porcentaje'])} %)"),
        ("Palabras", lambda a: fmt(aut[a]["palabras"])),
        ("Caracteres", lambda a: fmt(aut[a]["caracteres"])),
        ("Prom. palabras / mensaje", lambda a: dec(aut[a]["prom_palabras"], 2)),
        ("Prom. caracteres / mensaje", lambda a: dec(aut[a]["prom_caracteres"], 1)),
        ("Preguntas", lambda a: fmt(aut[a]["preguntas"])),
        ("Exclamaciones", lambda a: fmt(aut[a]["exclamaciones"])),
        ("Mensajes en mayúsculas", lambda a: fmt(aut[a]["mayusculas"])),
        ("Mensajes solo de emojis", lambda a: fmt(aut[a]["solo_emoji"])),
        ("Stickers", lambda a: fmt(aut[a]["stickers"])),
        ("Fotos", lambda a: fmt(aut[a]["imagenes"])),
        ("Videos", lambda a: fmt(aut[a]["videos"])),
        ("Audios", lambda a: fmt(aut[a]["audios"])),
        ("Documentos", lambda a: fmt(aut[a]["documentos"])),
        ("Emojis", lambda a: fmt(aut[a]["emojis"])),
        ("Mensajes con risa", lambda a: fmt(aut[a]["risas"])),
        ("Editados", lambda a: fmt(aut[a]["editados"])),
        ("Eliminados", lambda a: fmt(aut[a]["eliminados"])),
        ("Multimedia omitida", lambda a: fmt(aut[a]["omitidos"])),
    ]
    comp_table = _html_table(["Métrica"] + authors,
                             [[_h(label)] + [fn(a) for a in authors] for label, fn in comp_rows])

    # ---------- año
    year_rows = []
    for y, c in stats["por_anio"].items():
        ya = stats["por_anio_autor"].get(y, {})
        year_rows.append([_h(y), f"<strong>{fmt(c)}</strong>"] + [fmt(ya.get(a, 0)) for a in authors])
    year_table = _html_table(["Año", "Total"] + authors, year_rows)

    # ---------- frases
    phrase_rows = []
    for name, d in stats["frases"].items():
        phrase_rows.append([_h(name), f"<strong>{fmt(d['total'])}</strong>"] +
                           [fmt(d["por_autor"].get(a, 0)) for a in authors])
    phrase_table = _html_table(["Frase", "Total"] + authors, phrase_rows)
    teamo_note = ""
    if stats.get("primer_te_amo"):
        p = stats["primer_te_amo"]
        yy, mm, dd = p["fecha"][:10].split("-")
        teamo_note = (f'<p class="callout">Primer “te amo”: <strong>{_h(p["autor"])}</strong> · '
                      f'{dd}/{mm}/{yy} {p["fecha"][11:16]} · <em>“{_h(p["texto"])}”</em></p>')

    # ---------- palabras
    word_cards = []
    for a in authors:
        sw = stats["top_palabras_autor_sin_stop"].get(a, [])[:10]
        rw = stats["top_palabras_autor"].get(a, [])[:8]
        word_cards.append(f"""
        <article class="card">
          <h3>{_h(a)}</h3>
          <div class="taglist">{''.join(f'<span class="tag">{_h(w)} <b>{fmt(n)}</b></span>' for w, n in sw)}</div>
          <p class="muted">Contando muletillas: {', '.join(f"{_h(w)} ({fmt(n)})" for w, n in rw)}</p>
        </article>""")
    word_cards = '<div class="persons">' + "".join(word_cards) + "</div>"

    emoji_rows = []
    em_aut = stats["top_emojis_autor"]
    for i, (e, n) in enumerate(stats["top_emojis"][:15]):
        cells = [f"<strong>{_h(e)}</strong>", fmt(n)]
        for a in authors:
            m = dict(em_aut.get(a, [])).get(e, 0)
            cells.append(fmt(m))
        emoji_rows.append(cells)
    emoji_table = _html_table(["Emoji", "Total"] + authors, emoji_rows)

    # ---------- horas
    hours = {int(k): v for k, v in stats["por_hora"].items()}
    hmax = max(hours.values()) if hours else 0
    hour_rows = []
    for hh in range(24):
        v = hours.get(hh, 0)
        pct_w = (100.0 * v / hmax) if hmax else 0
        hour_rows.append([
            f"{hh:02d}:00",
            f'<div class="bar"><span style="width:{pct_w:.1f}%"></span></div>',
            fmt(v),
        ])
    hour_table = _html_table(["Hora", "Distribución", "Mensajes"], hour_rows)
    wd_rows = []
    for k, v in sorted(stats["por_dia_semana"].items(), key=lambda kv: -kv[1]):
        wd_rows.append([DIAS[int(k)].capitalize(), fmt(v)])
    wd_table = _html_table(["Día", "Mensajes"], wd_rows)

    # ---------- respuesta
    rt_rows = []
    for a in authors:
        d = stats["tiempo_respuesta"].get(a, {})
        rt_rows.append([
            _h(a), fmt(d.get("respuestas", 0)),
            human_duration(d.get("mediana_s", 0)),
            human_duration(d.get("promedio_s", 0)),
            dec(d.get("pct_30s", 0)) + " %",
            dec(d.get("pct_1min", 0)) + " %",
            dec(d.get("pct_5min", 0)) + " %",
        ])
    rt_table = _html_table(["", "Respuestas", "Mediana", "Promedio", "< 30 s", "< 1 min", "< 5 min"], rt_rows)

    # ---------- silencios / sesiones / rachas
    def fmt_iso(s):
        return s[:16].replace("T", " ")

    silence_rows = [[dec(g["horas"]) + " h", fmt_iso(g["desde"]), fmt_iso(g["hasta"]),
                     _h(g["autor_antes"]) + " → " + _h(g["autor_despues"])]
                    for g in stats["top_silencios"]]
    silence_table = _html_table(["Horas", "Desde", "Hasta", "Quién habló"], silence_rows)
    racha_rows = [[fmt(n), f"{a} → {b}"] for n, a, b in stats["top_rachas"]]
    racha_table = _html_table(["Días seguidos", "Rango"], racha_rows)

    sm = stats["sesion_max"]
    session_callout = (
        f'<p class="callout">Sesión más larga: <strong>{human_duration(sm["minutos"] * 60)}</strong> '
        f'({fmt(sm["minutos"])} min) · {fmt(sm["mensajes"])} mensajes · '
        f'{fmt_iso(sm["inicio"])} → {fmt_iso(sm["fin"])}</p>')

    # ---------- largos
    long_html = []
    for m in stats["mensajes_mas_largos"]:
        yy, mm, dd = m["fecha"][:10].split("-")
        long_html.append(
            f'<article class="card"><div class="kv"><span>{dd}/{mm}/{yy}</span>'
            f'<b>{_h(m["autor"])} · {fmt(m["caracteres"])} car.</b></div>'
            f'<blockquote>{_h(m["texto"][:400])}</blockquote></article>')
    long_html = '<div class="longs">' + "".join(long_html) + "</div>" if long_html else ""

    # ---------- extras en desplegables
    def mini_list(items, fmt_item):
        return "<ul class='plain'>" + "".join(f"<li>{fmt_item(x)}</li>" for x in items) + "</ul>"

    extras = []
    extras.append(f"""
      <details class="fold"><summary>Top días, meses y horas por persona</summary>
        <h4>Top 10 días</h4>
        {_html_table(['Día', 'Mensajes'], [[f'{d[8:10]}/{d[5:7]}/{d[:4]}', fmt(c)] for d, c in stats['top_dias']])}
        <h4>Top 5 meses</h4>
        {_html_table(['Mes', 'Mensajes'], [[k, fmt(v)] for k, v in sorted(stats['por_mes'].items(), key=lambda kv: -kv[1])[:5]])}
        <h4>Top días por persona</h4>
        {_html_table(['Persona', 'Días'], [[_h(a), ' · '.join(f"{d[8:10]}/{d[5:7]}/{d[:4]} ({fmt(c)})" for d, c in stats['top_dias_autor'].get(a, []))] for a in authors])}
        <h4>Horas pico por persona</h4>
        {_html_table(['Persona', 'Horas'], [[_h(a), ' · '.join(f"{int(hh):02d}:00 ({fmt(c)})" for hh, c in stats['top_horas_autor'].get(a, []))] for a in authors])}
        <h4>Primero y último del día</h4>
        {_html_table(['Rol'] + authors, [['Abre el día'] + [fmt(stats['primer_mensaje_del_dia'].get(a, 0)) for a in authors], ['Cierra el día'] + [fmt(stats['ultimo_mensaje_del_dia'].get(a, 0)) for a in authors]])}
      </details>""")
    extras.append(f"""
      <details class="fold"><summary>Bigramas, mensajes repetidos y monólogos</summary>
        <h4>Bigramas más usados (sin muletillas)</h4>
        {mini_list(stats['top_bigramas'], lambda x: f"“{_h(x[0])}” — {fmt(x[1])}")}
        <h4>Mensajes exactos más repetidos</h4>
        {mini_list(stats['mensajes_repetidos'], lambda x: f"“{_h(x[0])}” ×{fmt(x[1])}")}
        <h4>Monólogos más largos</h4>
        {_html_table(['Persona', 'Seguidos (total)', 'Seguidos (solo texto)'], [[_h(a), fmt(stats['monologo_max'].get(a, {}).get('mensajes', 0)), fmt(stats['monologo_texto_max'].get(a, {}).get('mensajes', 0))] for a in authors])}
      </details>""")
    if stats.get("sistema"):
        extras.append(f"""
      <details class="fold"><summary>Mensajes de sistema detectados</summary>
        {mini_list(stats['sistema'], lambda x: f"×{fmt(x[1])}: {_h(x[0])}")}
      </details>""")
    extras_html = "".join(extras)

    # ---------- top sticker / autor texto
    top_sticker_line = ""
    if st.get("top"):
        s0 = st["top"][0]
        top_sticker_line = (f'<p class="lead">Sticker más usado: <code>{_h(s0["archivo"])}</code> '
                            f'({fmt(s0["veces"])} veces). Stickers distintos: {fmt(st["distintos"])}.</p>')

    css = """
:root{--bg:#0b141a;--panel:#111f28;--panel2:#162a35;--line:#213b48;--text:#e9f1f5;--muted:#93aab6;--accent:#25d366;--accent2:#5ee6a8;--pink:#ff7eb6;--radius:16px}
*{box-sizing:border-box}
html{scroll-behavior:smooth}
body{margin:0;background:radial-gradient(1200px 600px at 85% -10%,#12352a 0%,transparent 55%),radial-gradient(900px 500px at 0% 10%,#15273f 0%,transparent 50%),var(--bg);color:var(--text);font:15px/1.55 system-ui,-apple-system,"Segoe UI",Roboto,Helvetica,Arial,sans-serif}
a{color:var(--accent2)}
.wrap{max-width:1180px;margin:0 auto;padding:28px 18px 70px}
.hero{padding:34px 28px;border:1px solid var(--line);border-radius:24px;background:linear-gradient(135deg,rgba(37,211,102,.15),rgba(17,31,40,.9) 45%,rgba(255,126,182,.08));box-shadow:0 20px 60px rgba(0,0,0,.35);margin-bottom:26px}
.kicker{letter-spacing:.14em;text-transform:uppercase;font-size:12px;color:var(--accent2);font-weight:700}
.hero h1{margin:8px 0 6px;font-size:clamp(28px,4vw,46px);line-height:1.08}
.hero .sub{margin:0;color:var(--muted)}
.hero .sub code{color:var(--text)}
.chips{display:flex;flex-wrap:wrap;gap:10px;margin-top:22px}
.chip{background:rgba(255,255,255,.04);border:1px solid var(--line);border-radius:14px;padding:10px 14px;min-width:128px;display:flex;flex-direction:column;gap:2px}
.chip b{font-size:19px;color:#fff}
.chip span{font-size:12px;color:var(--muted)}
h2{font-size:24px;margin:38px 0 12px;display:flex;align-items:center;gap:10px}
h2::before{content:"";width:6px;height:24px;border-radius:6px;background:linear-gradient(var(--accent),var(--pink))}
h3{font-size:17px;margin:0 0 10px}
h4{font-size:14px;color:var(--muted);margin:18px 0 8px;text-transform:uppercase;letter-spacing:.08em}
.lead{color:var(--muted);margin:0 0 14px}
.persons{display:grid;grid-template-columns:repeat(auto-fit,minmax(300px,1fr));gap:16px}
.card{background:linear-gradient(180deg,var(--panel),var(--panel2));border:1px solid var(--line);border-radius:var(--radius);padding:18px}
.person-head{display:flex;justify-content:space-between;align-items:baseline;gap:10px}
.pct{color:var(--accent2);font-weight:700}
.bignum{font-size:40px;font-weight:800;letter-spacing:-.02em;margin:2px 0 14px;color:#fff}
.bignum small{font-size:13px;font-weight:500;color:var(--muted);letter-spacing:0}
.kv-grid{display:grid;grid-template-columns:1fr 1fr;gap:8px 14px}
.kv{display:flex;justify-content:space-between;gap:8px;border-bottom:1px dashed rgba(255,255,255,.07);padding:4px 0;font-size:13px}
.kv span{color:var(--muted)}
.tw{overflow:auto;border:1px solid var(--line);border-radius:14px;margin:10px 0 18px;background:rgba(10,20,26,.5)}
table{width:100%;border-collapse:collapse;font-size:13.5px}
th,td{padding:9px 12px;border-bottom:1px solid rgba(255,255,255,.06);text-align:left;vertical-align:top}
th{position:sticky;top:0;background:#142731;color:var(--accent2);font-size:12px;letter-spacing:.05em;text-transform:uppercase;z-index:1}
tbody tr:hover{background:rgba(37,211,102,.05)}
tbody tr:last-child td{border-bottom:0}
ol.curios{list-style:none;counter-reset:c;padding:0;margin:0;display:grid;gap:10px}
ol.curios li{counter-increment:c;background:var(--panel);border:1px solid var(--line);border-radius:14px;padding:14px 16px 14px 54px;position:relative}
ol.curios li::before{content:counter(c);position:absolute;left:14px;top:13px;width:28px;height:28px;border-radius:50%;display:grid;place-items:center;background:linear-gradient(135deg,var(--accent),var(--accent2));color:#062b18;font-weight:800;font-size:13px}
.qa{background:var(--panel);border:1px solid var(--line);border-radius:14px;margin:10px 0;overflow:hidden}
.qa summary{cursor:pointer;padding:14px 16px;font-weight:600;list-style:none;display:flex;gap:10px;align-items:baseline}
.qa summary::-webkit-details-marker{display:none}
.qa summary::after{content:"＋";margin-left:auto;color:var(--accent2);font-weight:500}
.qa[open] summary::after{content:"－"}
.qa summary span{color:var(--accent2);font-variant-numeric:tabular-nums}
.answer{padding:0 16px 16px 42px;color:#cfe0e8}
.btn{cursor:pointer;background:rgba(37,211,102,.12);color:var(--accent2);border:1px solid rgba(37,211,102,.35);border-radius:10px;padding:8px 12px;font:inherit;font-size:13px}
.stk-grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(165px,1fr));gap:14px}
.stk{margin:0;background:linear-gradient(180deg,var(--panel),var(--panel2));border:1px solid var(--line);border-radius:18px;padding:14px;text-align:center}
.stk-img{height:150px;display:grid;place-items:center;background:rgba(0,0,0,.18);border-radius:12px;margin-bottom:10px;overflow:hidden}
.stk-img img{max-width:100%;max-height:100%;object-fit:contain;border-radius:12px}
.stk figcaption{display:flex;flex-direction:column;gap:4px;font-size:13px}
.stk figcaption span{color:var(--muted);font-size:12px}
code{font-family:ui-monospace,SFMono-Regular,Consolas,monospace;font-size:.9em;background:rgba(255,255,255,.07);padding:1px 5px;border-radius:5px;word-break:break-word}
.callout{background:rgba(37,211,102,.08);border:1px solid rgba(37,211,102,.25);border-radius:12px;padding:12px 14px;margin:10px 0 16px}
.muted{color:var(--muted);font-size:12.5px;margin:10px 0 0}
.taglist{display:flex;flex-wrap:wrap;gap:8px}
.tag{background:rgba(37,211,102,.1);border:1px solid rgba(37,211,102,.22);border-radius:999px;padding:5px 10px;font-size:13px}
.tag b{color:var(--accent2)}
.longs{display:grid;gap:12px}
blockquote{margin:10px 0 0;padding:10px 14px;border-left:3px solid var(--pink);background:rgba(0,0,0,.18);border-radius:0 10px 10px 0;white-space:pre-wrap;font-size:13px;color:#cfe0e8}
.bar{height:10px;background:rgba(255,255,255,.06);border-radius:999px;overflow:hidden;min-width:120px;margin-top:5px}
.bar span{display:block;height:100%;background:linear-gradient(90deg,var(--accent),var(--accent2));border-radius:999px}
.fold{background:var(--panel);border:1px solid var(--line);border-radius:14px;margin:10px 0;padding:0 16px}
.fold>summary{cursor:pointer;padding:14px 0;font-weight:600}
.fold[open]{padding-bottom:14px}
ul.plain{margin:0;padding-left:18px;columns:2 260px;font-size:13px}
ul.plain li{margin:3px 0}
.footer{margin-top:40px;color:var(--muted);font-size:12.5px;border-top:1px solid var(--line);padding-top:16px}
@media(max-width:640px){.hero{padding:22px 18px}.kv-grid{grid-template-columns:1fr}.wrap{padding:16px 12px 50px}}
@media print{body{background:#fff;color:#111}.hero,.card,.qa,.fold,ol.curios li{background:#fff;border-color:#ccc;box-shadow:none}.qa{break-inside:avoid}}
"""
    js = """
<script>
function toggleAllQA(open){
  document.querySelectorAll('details.qa').forEach(function(d){ d.open = open; });
}
</script>"""

    html = f"""<!doctype html>
<html lang="es">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{_h(APP_NAME)} · {_h(meta.get('titulo') or meta.get('archivo', 'Chat'))}</title>
<style>{css}</style>
</head>
<body>
<div class="wrap">
  <header class="hero">
    <div class="kicker">{_h(APP_NAME)} · v{VERSION}</div>
    <h1>Informe del chat</h1>
    <p class="sub">Archivo: <code>{_h(meta.get('archivo', ''))}</code> · Período: {d1}/{m1}/{y1} {first[11:16]} → {d2}/{m2}/{y2} {last[11:16]}</p>
    {chips(hero_chips)}
  </header>

  <section>
    <h2>Resumen por persona</h2>
    {cards_html}
  </section>

  <section>
    <h2>Datos curiosos</h2>
    <ol class="curios">{curios}</ol>
  </section>

  <section>
    <h2>Preguntas para jugar</h2>
    <p class="lead">Pensá tu respuesta antes de abrir cada una. <button class="btn" type="button" onclick="toggleAllQA(true)">Mostrar todas</button> <button class="btn" type="button" onclick="toggleAllQA(false)">Ocultar todas</button></p>
    {preguntas}
  </section>

  {stickers_section}

  <section>
    <h2>Tabla comparativa</h2>
    {comp_table}
    <p class="lead">Totales: {fmt(stats['mensajes_totales'])} mensajes · {fmt(stats['palabras_totales'])} palabras ({fmt(stats['palabras_unicas'])} distintas) · {fmt(t['stickers'])} stickers · {fmt(t['imagenes'])} fotos · {fmt(t['videos'])} videos · {fmt(t['audios'])} audios · {fmt(t['documentos'])} documentos · {fmt(t['omitidos'])} multimedia omitida · {fmt(t['eliminados'])} eliminados · {fmt(t['editados'])} editados.</p>
  </section>

  <section>
    <h2>Actividad por año</h2>
    {year_table}
    {_html_table(['Ranking', 'Mensajes'], [[_h(k), fmt(v)] for k, v in sorted(stats['por_mes'].items(), key=lambda kv: -kv[1])[:5]])}
  </section>

  <section>
    <h2>Frases y cariño</h2>
    {teamo_note}
    {phrase_table}
  </section>

  <section>
    <h2>Palabras más usadas</h2>
    <p class="lead">Global sin muletillas: {' · '.join(f"{_h(w)} ({fmt(n)})" for w, n in stats['top_palabras_global'])}</p>
    {word_cards}
  </section>

  <section>
    <h2>Emojis</h2>
    {emoji_table}
  </section>

  <section>
    <h2>Ritmo, horarios y tiempos</h2>
    <p class="lead">Entre las 22:00 y las 04:59 se envió el <strong>{dec(stats['pct_nocturno_22_5'])} %</strong> de los mensajes.</p>
    <div class="persons">
      <article class="card"><h3>Por hora del día</h3>{hour_table}</article>
      <article class="card"><h3>Por día de la semana</h3>{wd_table}</article>
    </div>
    <h3 style="margin-top:22px">Tiempo de respuesta (cuando contesta el otro)</h3>
    {rt_table}
    <h3>Sesiones y silencios</h3>
    {session_callout}
    <p class="lead">Sesiones (corte de {dec(meta.get('session_gap_min', 60), 0)} min): {fmt(stats['sesiones'])} · duración promedio {dec(stats['sesion_prom_min'])} min.</p>
    {silence_table}
    <h3>Rachas más largas</h3>
    {racha_table}
  </section>

  <section>
    <h2>Mensajes más largos</h2>
    {long_html or '<p class="lead">No hay mensajes de texto.</p>'}
  </section>

  <section>
    <h2>Más detalles</h2>
    {extras_html}
  </section>

  <footer class="footer">
    Generado con {_h(APP_NAME)} v{VERSION} · {datetime.now().strftime('%d/%m/%Y %H:%M')} · Metodología: se excluyen mensajes de sistema; palabras normalizadas (minúsculas, sin tildes, conservando ñ); stickers agrupados por contenido (MD5) cuando los archivos están disponibles, si no por nombre; “te amo” incluye variantes como “te amooo”, “t amo” y “teamo”. El export de WhatsApp no incluye registro de llamadas.
  </footer>
</div>
{js}
</body>
</html>"""
    return html


# --------------------------------------------------------------------------- #
#  Flujo principal
# --------------------------------------------------------------------------- #

def desktop_notify(msg, kind="info", title=APP_NAME):
    try:
        if shutil.which("notify-send"):
            subprocess.run(["notify-send", title, msg], capture_output=True)
            return
    except Exception:
        pass


def run_analysis(chat_path: Path, out_arg, args):
    chat_path = Path(chat_path).expanduser()
    if not chat_path.exists():
        # quizás es un .zip pasado como ruta
        raise SystemExit(f"No existe: {chat_path}")
    chat_txt, media_dir, cleanup, source, title = unpack_input(chat_path)
    try:
        lines = read_lines(chat_txt)
        msgs, system, bad, date_order = parse_chat(lines, args.date_order)
        if not msgs:
            raise SystemExit("No se encontraron mensajes de usuarios. ¿Es un export válido de WhatsApp?")

        # carpeta de salida
        if out_arg:
            out_dir = Path(out_arg).expanduser()
            if out_dir.is_dir() and (out_dir / "informe.md").exists():
                out_dir = unique_dir(out_dir)
        else:
            base = Path(source).parent
            out_dir = unique_dir(base / ("Analisis - " + safe_filename(title)))
        out_dir.mkdir(parents=True, exist_ok=True)

        meta = {
            "app": APP_NAME,
            "version": VERSION,
            "archivo": chat_txt.name,
            "origen": str(source),
            "titulo": title,
            "date_order": date_order,
            "session_gap_min": args.session_gap,
            "generado": datetime.now().isoformat(timespec="seconds"),
        }
        stats = compute_stats(msgs, system, bad, meta, media_dir,
                              session_gap_min=args.session_gap)

        # exportar stickers top
        exported = []
        if not args.no_stickers_png:
            exported = export_top_stickers(stats, media_dir, out_dir,
                                           limit=args.max_stickers_png)
        stats["stickers"]["exportados_png"] = exported

        # archivos
        informe = build_informe(stats)
        reporte = build_reporte_extendido(stats)
        html_informe = build_html(stats, out_dir, exported)
        (out_dir / "informe.html").write_text(html_informe, encoding="utf-8")
        (out_dir / "informe.md").write_text(informe, encoding="utf-8")
        (out_dir / "reporte.md").write_text(reporte, encoding="utf-8")
        (out_dir / "stats.json").write_text(
            json.dumps(plain(stats), ensure_ascii=False, indent=2), encoding="utf-8")
        return stats, out_dir, exported
    finally:
        if cleanup:
            shutil.rmtree(cleanup, ignore_errors=True)


def print_summary(stats, out_dir, exported):
    authors = stats["orden_autores"]
    aut = stats["autores"]
    print()
    print("=" * 68)
    print(f"  {APP_NAME} — análisis listo")
    print("=" * 68)
    print(f"  Chat: {stats['meta']['archivo']}")
    first = stats["primer_mensaje"]
    last = stats["ultimo_mensaje"]
    nd = stats['dias_calendario']
    print(f"  Período: {first[:10]} → {last[:10]}  ({fmt(nd)} {'día' if nd == 1 else 'días'})")
    print(f"  Mensajes: {fmt(stats['mensajes_totales'])}  ·  "
          f"{fmt(round(stats['prom_mensajes_por_dia_activo']))}/día activo")
    for a in authors:
        d = aut[a]
        print(f"    - {a}: {fmt(d['mensajes'])} msgs ({dec(d['porcentaje'])} %) · "
              f"{fmt(d['palabras'])} palabras · {fmt(d['stickers'])} stickers · "
              f"{fmt(d['imagenes'])} fotos · {fmt(d['audios'])} audios")
    st = stats["stickers"]
    if st["top"]:
        t1 = st["top"][0]
        print(f"  Sticker más usado: {t1['archivo']} ({fmt(t1['veces'])} veces)")
    ta = stats["te_amo_variantes"]
    if ta["total"]:
        print(f"  'Te amo' (con variantes): {fmt(ta['total'])} → " +
              ", ".join(f"{a} {fmt(n)}" for a, n in ta["por_autor"].items()))
    tp = stats["top_palabras_global"]
    if tp:
        print(f"  Palabra más usada (sin muletillas): '{tp[0][0]}' ({fmt(tp[0][1])})")
    for a in authors:
        lst = stats["top_palabras_autor_sin_stop"].get(a) or []
        if lst:
            print(f"    {a}: " + ", ".join(f"{w} ({fmt(n)})" for w, n in lst[:3]))
    print()
    print(f"  Resultados en: {out_dir}")
    for f in ("informe.html", "informe.md", "reporte.md", "stats.json"):
        print(f"    · {f}")
    if exported:
        print("    · stickers_top/ (" + str(len(exported)) + " PNG)")
    print()


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    parser = argparse.ArgumentParser(
        prog="whatsapp_stats.py",
        description=f"{APP_NAME} — estadísticas completas de cualquier chat exportado de WhatsApp (.txt o .zip).",
    )
    parser.add_argument("chat", nargs="?", help="Chat exportado (.txt o .zip). Si se omite, abre el selector.")
    parser.add_argument("-o", "--out", help="Carpeta de salida (por defecto: junto al chat).")
    parser.add_argument("--date-order", choices=["auto", "dmy", "mdy"], default="auto",
                        help="Orden de fecha en el export (por defecto: auto).")
    parser.add_argument("--session-gap", type=float, default=60,
                        help="Minutos de silencio que cortan una sesión (por defecto: 60).")
    parser.add_argument("--max-stickers-png", type=int, default=6,
                        help="Cuántos stickers top exportar como PNG (por defecto: 6).")
    parser.add_argument("--no-stickers-png", action="store_true",
                        help="No convertir/exportar stickers a PNG.")
    parser.add_argument("--version", action="version", version=f"{APP_NAME} {VERSION}")
    args = parser.parse_args(argv)

    gui_mode = False
    if not args.chat:
        if os.environ.get("DISPLAY") and shutil.which("zenity"):
            gui_mode = True
            p = choose_file_gui()
            if p is None:
                print("Cancelado.")
                return 0
            chat = p
        else:
            chat = choose_file_cli()
            if chat is None:
                print("Cancelado.")
                return 0
    else:
        chat = Path(args.chat)

    try:
        stats, out_dir, exported = run_analysis(chat, args.out, args)
    except SystemExit as e:
        msg = str(e)
        if gui_mode and msg:
            subprocess.run(["zenity", "--error", "--title=" + APP_NAME, "--text=" + msg],
                           capture_output=True)
        print(msg, file=sys.stderr)
        return 1
    except Exception as e:
        msg = f"Error inesperado: {e}"
        if gui_mode:
            subprocess.run(["zenity", "--error", "--title=" + APP_NAME, "--text=" + msg],
                           capture_output=True)
        print(msg, file=sys.stderr)
        return 1

    print_summary(stats, out_dir, exported)

    if gui_mode:
        desktop_notify("Análisis listo: " + str(out_dir))
        subprocess.run([
            "zenity", "--info", "--title=Análisis listo",
            "--width=560",
            f"--text=Se generó el análisis de {stats['meta']['archivo']}.\n\n"
            f"Mensajes: {fmt(stats['mensajes_totales'])}\n"
            f"Resultados en:\n{out_dir}",
        ], capture_output=True)
        r = subprocess.run([
            "zenity", "--question", "--title=Análisis listo",
            "--text=¿Abrir el informe en el navegador?",
        ], capture_output=True)
        if r.returncode == 0:
            html_file = out_dir / "informe.html"
            target = html_file if html_file.exists() else out_dir
            if shutil.which("xdg-open"):
                subprocess.run(["xdg-open", str(target)], capture_output=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
