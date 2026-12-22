#!/usr/bin/env bash
# Lanzador de WhatsApp Chat Stats
# Uso:
#   ./abrir-whatsapp-stats.sh                 # abre el selector de archivos
#   ./abrir-whatsapp-stats.sh "chat.txt"      # analiza ese archivo
#   ./abrir-whatsapp-stats.sh "export.zip" -o "salida"
set -euo pipefail
DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
exec python3 "$DIR/whatsapp_stats.py" "$@"
